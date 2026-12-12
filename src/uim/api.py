"""
High-level Python API.

Example:
    >>> import uim
    >>> report = uim.evaluate("screenshot.png", metrics=["m1", "m4", "m15"])
    >>> report.metrics["m4"].results[0].value
    0.0363

``evaluate`` accepts an image (path, bytes, PIL image, data URL, or Base64)
or a URL. URLs are captured with Playwright, which also records the DOM for
metrics that analyze the rendered document.
"""

import datetime as dt
import logging
import math
import pathlib
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import numpy as np

from uim import reference, registry
from uim.common import image_utils
from uim.common.constants import GUIType
from uim.environment import environment
from uim.exceptions import ValidationError

if TYPE_CHECKING:
    from uim.standards import StandardsConfig, StandardsReport

log = logging.getLogger(__name__)


# ----------------------------------------------------------------------------
# Result containers
# ----------------------------------------------------------------------------


@dataclass
class ResultValue:
    """One result of a metric (a number or an image)."""

    id: str
    name: str
    type: str
    value: Any
    percentile: float | None = None
    judgment: str | None = None
    label: str | None = None

    @property
    def is_image(self) -> bool:
        return self.type == "b64"

    def to_dict(self, include_images: bool = False) -> dict[str, Any]:
        data = {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "value": self.value,
            "percentile": self.percentile,
            "judgment": self.judgment,
            "label": self.label,
        }
        if self.is_image and not include_images:
            data["value"] = None if self.value is None else "<image>"
        return data


@dataclass
class MetricResult:
    """Results of one metric for one GUI."""

    metric_id: str
    name: str
    results: list[ResultValue] = field(default_factory=list)
    execution_time: float = 0.0
    error: str | None = None
    skipped: bool = False

    @property
    def ok(self) -> bool:
        return self.error is None and not self.skipped

    @property
    def values(self) -> list[Any]:
        return [r.value for r in self.results]

    def to_dict(self, include_images: bool = False) -> dict[str, Any]:
        return {
            "metric": self.metric_id,
            "name": self.name,
            "execution_time": round(self.execution_time, 4),
            "error": self.error,
            "skipped": self.skipped,
            "results": [r.to_dict(include_images) for r in self.results],
        }


@dataclass
class Evaluation:
    """Evaluation of one GUI against a set of metrics."""

    image: str
    gui_type: GUIType
    metrics: dict[str, MetricResult]
    url: str | None = None
    segments: dict[str, Any] | None = None
    dom: dict[str, Any] | None = None
    started_at: str = ""
    duration: float = 0.0
    segmentation_time: float | None = None
    uim_version: str = ""
    environment: dict[str, Any] = field(default_factory=dict)
    reference_dataset: str | None = None
    # Results of the domain standards checks, if a configuration was given
    standards: "StandardsReport | None" = None

    def to_dict(self, include_images: bool = False) -> dict[str, Any]:
        """JSON-serializable representation. Images are omitted unless requested."""
        data: dict[str, Any] = {
            "uim_version": self.uim_version,
            "environment": self.environment,
            "started_at": self.started_at,
            "duration": round(self.duration, 4),
            "gui_type": self.gui_type.name.lower(),
            "url": self.url,
            "reference_dataset": self.reference_dataset,
            "segmentation_time": self.segmentation_time,
            "image": self.image if include_images else None,
            "metrics": {k: v.to_dict(include_images) for k, v in self.metrics.items()},
        }
        if self.standards is not None:
            data["standards"] = self.standards.to_dict()
        return data

    def to_record(self) -> dict[str, Any]:
        """Flat mapping of numeric result ids to values (one row of a results table)."""
        record: dict[str, Any] = {"reference_dataset": self.reference_dataset}
        for mr in self.metrics.values():
            record[f"{mr.metric_id}_time"] = round(mr.execution_time, 4)
            for r in mr.results:
                if not r.is_image:
                    record[r.id] = r.value
            if mr.error:
                record[f"{mr.metric_id}_error"] = mr.error
        return record

    def save_images(self, directory: pathlib.Path | str, prefix: str = "") -> list[pathlib.Path]:
        """Write the input image and all image results as PNG files."""
        directory = pathlib.Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        written = [directory / f"{prefix}input.png"]
        image_utils.write_image(self.image, written[0])
        for mr in self.metrics.values():
            for r in mr.results:
                if r.is_image and isinstance(r.value, str):
                    path = directory / f"{prefix}{r.id}.png"
                    image_utils.write_image(r.value, path)
                    written.append(path)
        return written


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------


def _version() -> str:
    from uim import __version__

    return __version__


def sanitize_value(value: Any) -> Any:
    """Convert NumPy scalars to Python numbers and non-finite floats to None."""
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def judge(result_meta: dict[str, Any], value: Any) -> tuple[str | None, str | None]:
    """
    Map a numeric value to the judgment of its score range in ``metadata.json``.

    Ranges are matched by their lower bounds, so values that fall between two
    ranges (for example 0.50005 between [0, 0.5] and [0.5001, 1]) still
    receive the judgment of the range below.
    """
    scores = result_meta.get("scores") or []
    if value is None or isinstance(value, str) or not scores:
        return None, None
    chosen = None
    for score in sorted(
        scores, key=lambda s: -math.inf if s["range"][0] is None else s["range"][0]
    ):
        lo = score["range"][0]
        if lo is None or value >= lo:
            chosen = score
    if chosen is None:
        chosen = scores[0]
    return chosen.get("judgment"), chosen.get("description")


def _build_results(
    spec: registry.MetricSpec,
    values: list[Any] | None,
    gui_type: GUIType,
    dataset: str | None = None,
) -> list[ResultValue]:
    if values is None:
        return []
    metas = spec.results
    if len(values) != len(metas):
        raise RuntimeError(
            f"Metric {spec.id} returned {len(values)} values, metadata defines {len(metas)} results"
        )
    out = []
    for meta, raw in zip(metas, values, strict=True):
        value = sanitize_value(raw)
        percentile = None
        judgment = label = None
        if meta["type"] != "b64":
            if dataset is not None and meta["type"] in ("int", "float"):
                percentile = reference.percentile_rank(meta["id"], value, dataset)
            # Score ranges of image metrics were derived from desktop screenshots, so they are
            # applied to desktop only. DOM metrics use standard thresholds (WCAG) for all GUI types.
            if spec.dom_required or gui_type is GUIType.DESKTOP:
                judgment, label = judge(meta, value)
        out.append(
            ResultValue(
                id=meta["id"],
                name=meta["name"],
                type=meta["type"],
                value=value,
                percentile=None if percentile is None else round(percentile, 1),
                judgment=judgment,
                label=label,
            )
        )
    return out


def resolve_reference(name: str | None, gui_type: GUIType) -> str | None:
    """Reference dataset for a request: the named one, or the default of the GUI type."""
    if name is None:
        return reference.default_dataset(gui_type.name.lower())
    available = reference.available_datasets()
    if name not in available:
        raise ValidationError(
            f"Unknown reference dataset '{name}'. Available: {', '.join(available) or 'none'}"
        )
    kind = reference.gui_type_of(name)
    if kind is not None and kind != gui_type.name.lower():
        raise ValidationError(
            f"Reference dataset '{name}' holds {kind} pages. "
            f"The evaluation is for {gui_type.name.lower()} GUIs."
        )
    return name


def applicable(spec: registry.MetricSpec, gui_type: GUIType, has_dom: bool) -> str | None:
    """Return the reason why a metric cannot run on this input, or None if it can."""
    if not spec.supports(gui_type):
        return f"{spec.id} is not defined for {gui_type.name.lower()} GUIs"
    if spec.dom_required and not has_dom:
        return f"{spec.id} analyzes the rendered document and needs a URL input"
    return None


def run_metric(
    spec: registry.MetricSpec,
    image: str,
    gui_type: GUIType,
    segments: dict[str, Any] | None = None,
    url: str | None = None,
    dom: dict[str, Any] | None = None,
    raise_errors: bool = False,
    reference_dataset: str | None = None,
) -> MetricResult:
    """Execute one metric and capture its results, runtime, and error."""
    start = time.perf_counter()
    try:
        spec.load()  # the first import of a metric module can take seconds
        start = time.perf_counter()
        values = spec.execute(
            image, gui_type=gui_type, gui_segments=segments, gui_url=url, gui_dom=dom
        )
        results = _build_results(spec, values, gui_type, reference_dataset)
        error = None
    except Exception as err:  # one failing metric must not abort the evaluation
        if raise_errors:
            raise
        log.exception("Metric %s failed", spec.id)
        results, error = [], f"{type(err).__name__}: {err}"
    return MetricResult(spec.id, spec.name, results, time.perf_counter() - start, error)


# ----------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------


def evaluate(
    image: image_utils.ImageSource | None = None,
    *,
    url: str | None = None,
    metrics: str | Iterable[str] | None = None,
    gui_type: GUIType | int | str = GUIType.DESKTOP,
    normalize: bool = True,
    segments: dict[str, Any] | None = None,
    dom: dict[str, Any] | None = None,
    capture_options: dict[str, Any] | None = None,
    on_preview: Callable[[str], None] | None = None,
    on_result: Callable[[MetricResult], None] | None = None,
    raise_errors: bool = False,
    commercial_only: bool = False,
    reference: str | None = None,
    standards: "StandardsConfig | dict[str, Any] | str | pathlib.Path | None" = None,
) -> Evaluation:
    """
    Evaluate a GUI against UIM metrics.

    Args:
        image: GUI screenshot (path, bytes, PIL image, data URL, or Base64 PNG)
        url: Web page to capture when no image is given. With an image, the URL is
            passed to metrics as context only.
        metrics: ``None``/``"all"``, a comma-separated string, or an iterable of metric ids.
            With ``None``/``"all"`` only metrics applicable to the input run; explicitly
            requested metrics that cannot run are reported as skipped.
        gui_type: ``"desktop"`` (1280 x 800) or ``"mobile"`` (390 x 844)
        normalize: Scale and crop the image to the canonical viewport (as in AIM 2)
        segments: Precomputed UI segmentation (skips the segmentation step)
        dom: Precomputed DOM snapshot (see :func:`uim.capture.capture`)
        capture_options: Keyword arguments for :func:`uim.capture.capture`
        on_preview: Called with the normalized input image before metrics run
        on_result: Called after each metric with its :class:`MetricResult`
        raise_errors: Re-raise metric exceptions (default: record them in the report)
        commercial_only: Select only metrics whose licenses allow commercial use. An explicit
            selection that contains a restricted metric raises :class:`ValidationError`.
        reference: Reference dataset for percentiles (see :func:`uim.reference.available_datasets`).
            ``None`` selects the default of the GUI type, or no percentiles if none is available.
            An unknown name raises :class:`ValidationError`.
        standards: Configuration of the domain standards checks (a
            :class:`uim.standards.StandardsConfig`, mapping, or TOML or JSON file). The
            results are in :attr:`Evaluation.standards`. A URL capture then collects the
            ``standards`` section of the DOM snapshot.

    Returns:
        :class:`Evaluation` with one :class:`MetricResult` per selected metric
    """
    started = time.perf_counter()
    started_at = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    gt = GUIType.parse(gui_type)
    explicit = not (
        metrics is None or (isinstance(metrics, str) and metrics.strip().lower() == "all")
    )
    specs = registry.resolve_metrics(metrics, commercial_only=commercial_only)
    dataset = resolve_reference(reference, gt)
    standards_config = None
    if standards is not None:
        from uim.standards import resolve_config

        standards_config = resolve_config(standards)
    wants_standards = standards_config is not None and standards_config.enabled

    if image is None:
        if url is None:
            raise ValidationError("Provide an image or a URL")
        from uim.capture import capture

        needs_dom = dom is None and (wants_standards or any(s.dom_required for s in specs))
        options = dict(capture_options or {})
        if wants_standards and dom is None:
            options["collect_standards"] = True
        captured = capture(url, gui_type=gt, collect_dom=needs_dom, **options)
        image_b64 = captured.image
        dom = dom if dom is not None else captured.dom
    else:
        image_b64 = image_utils.load_image(image)
    if normalize:
        image_b64 = image_utils.crop_image(image_b64, gui_type=gt)
    if on_preview is not None:
        on_preview(image_b64)

    runnable, results = [], {}
    for spec in specs:
        reason = applicable(spec, gt, dom is not None)
        if reason is None:
            runnable.append(spec)
        elif explicit:
            results[spec.id] = MetricResult(spec.id, spec.name, error=reason, skipped=True)

    segmentation_time = None
    if segments is None and any(s.segmentation_required for s in runnable):
        from uim.segmentation import segment

        t0 = time.perf_counter()
        segments = segment(image_b64, gui_type=gt)
        segmentation_time = round(time.perf_counter() - t0, 4)

    for spec in runnable:
        mr = run_metric(spec, image_b64, gt, segments, url, dom, raise_errors, dataset)
        results[spec.id] = mr
        if on_result is not None:
            on_result(mr)

    ordered = {s.id: results[s.id] for s in specs if s.id in results}
    standards_report = None
    if standards_config is not None:
        from uim.standards import check

        standards_report = check(dom, standards_config)
    return Evaluation(
        image=image_b64,
        gui_type=gt,
        metrics=ordered,
        url=url,
        segments=segments,
        dom=dom,
        started_at=started_at,
        duration=time.perf_counter() - started,
        segmentation_time=segmentation_time,
        uim_version=_version(),
        environment=environment(),
        reference_dataset=dataset,
        standards=standards_report,
    )
