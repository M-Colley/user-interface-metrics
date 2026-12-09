"""
Metric registry.

Discovers metric packages (``uim/metrics/m<number>/``), reads their
``metadata.json``, and imports implementations lazily, so that listing
metrics never loads heavy optional dependencies such as PyTorch.
"""

import functools
import importlib
import importlib.resources
import inspect
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from uim.common.constants import GUIType
from uim.exceptions import MissingDependencyError, UnknownMetricError

_METRIC_DIR = re.compile(r"^m(\d+)$")

# Optional dependency -> pip extra that installs it
_EXTRAS: dict[str, str] = {
    "torch": "ml",
    "torchvision": "ml",
    "keras": "ml",
    "h5py": "ml",
    "rapidocr": "segmentation",
    "onnxruntime": "segmentation",
    "playwright": "capture",
    "textstat": "text",
}


def missing_dependency(err: ImportError, what: str) -> MissingDependencyError:
    """Translate an ImportError into an actionable MissingDependencyError."""
    module = (err.name or "").split(".")[0]
    extra = _EXTRAS.get(module)
    hint = f'pip install "user-interface-metrics[{extra}]"' if extra else f"pip install {module}"
    return MissingDependencyError(
        f"{what} requires the optional dependency '{module}'. Install it with: {hint}"
    )


@dataclass(frozen=True)
class MetricSpec:
    """A metric: its metadata and a lazily imported implementation."""

    id: str
    module_name: str
    metadata: dict[str, Any] = field(repr=False, compare=False, hash=False)

    @property
    def number(self) -> int:
        return int(self.id[1:])

    @property
    def name(self) -> str:
        return self.metadata["name"]

    @property
    def category(self) -> str:
        return self.metadata["category"]

    @property
    def segmentation_required(self) -> bool:
        return bool(self.metadata.get("segmentation_required", False))

    @property
    def dom_required(self) -> bool:
        return bool(self.metadata.get("dom_required", False))

    @property
    def gui_types(self) -> tuple[GUIType, ...]:
        return tuple(GUIType.parse(t) for t in self.metadata.get("gui_types", ["desktop"]))

    @property
    def results(self) -> list[dict[str, Any]]:
        return self.metadata["results"]

    def supports(self, gui_type: GUIType) -> bool:
        return gui_type in self.gui_types

    def load(self) -> type:
        """Import the implementation class (raises MissingDependencyError for absent extras)."""
        return _load_class(self.module_name, self.id)

    def execute(
        self,
        gui_image: str,
        *,
        gui_type: GUIType | int = GUIType.DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
        gui_dom: dict[str, Any] | None = None,
    ) -> list[Any] | None:
        """Run the metric, passing only the keyword arguments its implementation accepts."""
        fn = self.load().execute_metric
        params = inspect.signature(fn).parameters
        accepts_any = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
        candidates = {
            "gui_type": int(gui_type),
            "gui_segments": gui_segments,
            "gui_url": gui_url,
            "gui_dom": gui_dom,
        }
        kwargs = {k: v for k, v in candidates.items() if accepts_any or k in params}
        return fn(gui_image, **kwargs)


@functools.cache
def _load_class(module_name: str, metric_id: str) -> type:
    try:
        module = importlib.import_module(module_name)
    except ImportError as err:
        if err.name and not err.name.startswith("uim"):
            raise missing_dependency(err, f"Metric {metric_id}") from err
        raise
    return module.Metric


@functools.cache
def _registry() -> dict[str, MetricSpec]:
    root = importlib.resources.files("uim.metrics")
    specs: list[MetricSpec] = []
    for entry in root.iterdir():
        if not (entry.is_dir() and _METRIC_DIR.match(entry.name)):
            continue
        metadata_file = entry / "metadata.json"
        if not metadata_file.is_file():
            continue
        modules = sorted(
            p.name[:-3]
            for p in entry.iterdir()
            if p.name.startswith(f"{entry.name}_") and p.name.endswith(".py")
        )
        if not modules:
            continue
        metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
        specs.append(MetricSpec(entry.name, f"uim.metrics.{entry.name}.{modules[0]}", metadata))
    specs.sort(key=lambda s: s.number)
    return {s.id: s for s in specs}


def list_metrics(
    category: str | None = None,
    gui_type: GUIType | int | str | None = None,
    include_dom: bool = True,
) -> list[MetricSpec]:
    """List metrics, optionally filtered by category, GUI type, and DOM requirement."""
    specs = list(_registry().values())
    if category is not None:
        specs = [s for s in specs if s.category.lower() == category.lower()]
    if gui_type is not None:
        gt = GUIType.parse(gui_type)
        specs = [s for s in specs if s.supports(gt)]
    if not include_dom:
        specs = [s for s in specs if not s.dom_required]
    return specs


def get_metric(metric_id: str) -> MetricSpec:
    """Return a metric by id (for example ``"m4"``)."""
    try:
        return _registry()[metric_id.strip().lower()]
    except KeyError:
        raise UnknownMetricError(
            f"Unknown metric '{metric_id}'. Available: {', '.join(_registry())}"
        ) from None


def resolve_metrics(selection: str | Iterable[str] | None) -> list[MetricSpec]:
    """
    Resolve a metric selection.

    Accepts ``None`` or ``"all"`` (every metric), a comma-separated string
    such as ``"m1,m4,m21"``, or an iterable of ids. Duplicates are removed and
    registry order is kept.
    """
    if selection is None or (isinstance(selection, str) and selection.strip().lower() == "all"):
        return list(_registry().values())
    ids = selection.split(",") if isinstance(selection, str) else list(selection)
    wanted = {get_metric(i).id for i in ids if i.strip()}
    return [s for s in _registry().values() if s.id in wanted]


@functools.cache
def categories() -> list[dict[str, Any]]:
    """Categories with the ids of their metrics, in display order."""
    data = json.loads(
        importlib.resources.files("uim.data")
        .joinpath("categories.json")
        .read_text(encoding="utf-8")
    )
    for cat in data:
        cat["metrics"] = [s.id for s in _registry().values() if s.category == cat["name"]]
    return data
