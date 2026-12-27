"""
Metric registry.

Discovers metric packages (``uim/metrics/m<number>/``) and the metrics of
installed add-ons (entry point group ``uim.metrics``), reads their
``metadata.json``, and imports implementations lazily, so that listing
metrics never loads heavy optional dependencies such as PyTorch.
"""

import functools
import importlib
import importlib.metadata
import importlib.resources
import inspect
import json
import re
import warnings
from collections.abc import Iterable
from dataclasses import dataclass, field
from importlib.resources.abc import Traversable
from typing import Any

from uim.common.constants import GUIType
from uim.exceptions import MissingDependencyError, UnknownMetricError, ValidationError

ENTRY_POINT_GROUP = "uim.metrics"

_METRIC_DIR = re.compile(r"^m(\d+)$")
# Names of add-ons and of the metric folders of add-ons
_ADDON_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
# Icon of an add-on category without an icon in its categories.json
_ADDON_ICON = "puzzle-piece"

# Optional dependency -> pip extra that installs it
_EXTRAS: dict[str, str] = {
    "torch": "ml",
    "pyfive": "ml",
    "rapidocr": "segmentation",
    "openvino": "segmentation",
    "playwright": "capture",
    "protego": "capture",
    "textstat": "text",
    "bs4": "standards",
    "soupsieve": "standards",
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
    addon: str | None = None
    """Name of the add-on that provides the metric; None for built-in metrics."""

    @property
    def number(self) -> int | None:
        """Number of a built-in metric (4 for ``m4``); None for add-on metrics."""
        match = _METRIC_DIR.match(self.id)
        return int(match.group(1)) if match else None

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
    def license(self) -> dict[str, Any]:
        """License entry of ``metadata.json`` (``spdx``, ``commercial_use``, optional ``note``)."""
        return self.metadata.get("license") or {}

    @property
    def commercial_use(self) -> bool:
        """True if the licenses of the code and models of the metric allow commercial use.

        A metric without a license entry counts as not allowed.
        """
        return self.license.get("commercial_use") is True

    @property
    def results(self) -> list[dict[str, Any]]:
        return self.metadata["results"]

    def supports(self, gui_type: GUIType) -> bool:
        return gui_type in self.gui_types

    def load(self) -> type[Any]:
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
        try:
            return fn(gui_image, **kwargs)
        except ModuleNotFoundError as err:
            # Some metrics import their optional dependency only when they run.
            if err.name and not err.name.startswith("uim"):
                raise missing_dependency(err, f"Metric {self.id}") from err
            raise


@functools.cache
def _load_class(module_name: str, metric_id: str) -> type[Any]:
    try:
        module = importlib.import_module(module_name)
    except ImportError as err:
        if err.name and not err.name.startswith("uim"):
            raise missing_dependency(err, f"Metric {metric_id}") from err
        raise
    return module.Metric


def _scan(
    root: Traversable, package: str, pattern: re.Pattern[str], addon: str | None = None
) -> list[MetricSpec]:
    """Metrics in the folders of ``root`` that hold ``metadata.json`` and ``<folder>_<name>.py``."""
    prefix = f"{addon}." if addon else ""
    specs: list[MetricSpec] = []
    for entry in root.iterdir():
        if not (entry.is_dir() and pattern.match(entry.name)):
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
        module_name = f"{package}.{entry.name}.{modules[0]}"
        specs.append(MetricSpec(prefix + entry.name, module_name, metadata, addon))
    return specs


@dataclass(frozen=True)
class Addon:
    """An installed package that provides metrics through the ``uim.metrics`` entry point group."""

    name: str
    package: str
    distribution: str | None
    version: str | None
    metrics: tuple[MetricSpec, ...]
    categories: tuple[dict[str, Any], ...]


def _entry_points() -> list[importlib.metadata.EntryPoint]:
    eps = importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
    return sorted(eps, key=lambda ep: ep.name)


def _natural_key(text: str) -> list[int | str]:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text)]


def _load_addon(ep: importlib.metadata.EntryPoint) -> Addon:
    root = importlib.resources.files(ep.module)
    metrics = []
    for spec in sorted(
        _scan(root, ep.module, _ADDON_NAME, ep.name), key=lambda s: _natural_key(s.id)
    ):
        if spec.metadata.get("id") == spec.id:
            metrics.append(spec)
        else:
            warnings.warn(
                f"Skipped the metric {spec.id} of the add-on '{ep.name}': "
                f"its metadata.json has the id '{spec.metadata.get('id')}'",
                stacklevel=4,
            )
    categories_file = root / "categories.json"
    extra = (
        json.loads(categories_file.read_text(encoding="utf-8")) if categories_file.is_file() else []
    )
    extra = [c for c in extra if isinstance(c, dict) and isinstance(c.get("name"), str)]
    dist = ep.dist
    return Addon(
        ep.name,
        ep.module,
        dist.name if dist else None,
        dist.version if dist else None,
        tuple(metrics),
        tuple(extra),
    )


@functools.cache
def addons() -> tuple[Addon, ...]:
    """
    Installed add-ons, sorted by name.

    An add-on registers a package in the entry point group ``uim.metrics``,
    for example ``biomech = "uim_biomech.uim_metrics"``. Each metric is a
    folder of that package with the layout of a built-in metric and has the
    ID ``<add-on name>.<folder>``. An optional ``categories.json`` in the
    package adds categories. A broken add-on is skipped with a warning.
    """
    found: dict[str, Addon] = {}
    for ep in _entry_points():
        if not _ADDON_NAME.match(ep.name) or ep.name in found:
            warnings.warn(
                f"Skipped the add-on '{ep.name}' ({ep.value}): add-on names must be "
                f"unique and match {_ADDON_NAME.pattern}",
                stacklevel=3,
            )
            continue
        try:
            found[ep.name] = _load_addon(ep)
        except Exception as err:  # a broken add-on must not break UIM
            warnings.warn(f"Skipped the add-on '{ep.name}' ({ep.value}): {err!r}", stacklevel=3)
    return tuple(found.values())


@functools.cache
def _registry() -> dict[str, MetricSpec]:
    builtin = _scan(importlib.resources.files("uim.metrics"), "uim.metrics", _METRIC_DIR)
    builtin.sort(key=lambda s: int(s.id[1:]))
    specs = {s.id: s for s in builtin}
    for addon in addons():
        specs.update((s.id, s) for s in addon.metrics)
    return specs


def list_metrics(
    category: str | None = None,
    gui_type: GUIType | int | str | None = None,
    include_dom: bool = True,
    commercial_only: bool = False,
) -> list[MetricSpec]:
    """
    List metrics, optionally filtered by category, GUI type, and DOM requirement.

    With ``commercial_only``, only metrics whose licenses allow commercial use remain.
    """
    specs = list(_registry().values())
    if category is not None:
        specs = [s for s in specs if s.category.lower() == category.lower()]
    if gui_type is not None:
        gt = GUIType.parse(gui_type)
        specs = [s for s in specs if s.supports(gt)]
    if not include_dom:
        specs = [s for s in specs if not s.dom_required]
    if commercial_only:
        specs = [s for s in specs if s.commercial_use]
    return specs


def get_metric(metric_id: str) -> MetricSpec:
    """Return a metric by id (for example ``"m4"``)."""
    try:
        return _registry()[metric_id.strip().lower()]
    except KeyError:
        raise UnknownMetricError(
            f"Unknown metric '{metric_id}'. Available: {', '.join(_registry())}"
        ) from None


def resolve_metrics(
    selection: str | Iterable[str] | None, commercial_only: bool = False
) -> list[MetricSpec]:
    """
    Resolve a metric selection.

    Accepts ``None`` or ``"all"`` (every metric), a comma-separated string
    such as ``"m1,m4,m21"``, or an iterable of ids. Duplicates are removed and
    registry order is kept.

    With ``commercial_only``, ``None`` and ``"all"`` select only metrics whose licenses
    allow commercial use. An explicit selection that contains a restricted metric raises
    :class:`~uim.exceptions.ValidationError`.
    """
    if selection is None or (isinstance(selection, str) and selection.strip().lower() == "all"):
        return [s for s in _registry().values() if s.commercial_use or not commercial_only]
    ids = selection.split(",") if isinstance(selection, str) else list(selection)
    wanted = {get_metric(i).id for i in ids if i.strip()}
    chosen = [s for s in _registry().values() if s.id in wanted]
    restricted = [s for s in chosen if commercial_only and not s.commercial_use]
    if restricted:
        raise ValidationError(
            "Metrics without a commercial-use license: "
            + ", ".join(
                f"{s.id} ({s.license.get('note') or 'no license information'})" for s in restricted
            )
        )
    return chosen


@functools.cache
def categories() -> list[dict[str, Any]]:
    """Categories with the ids of their metrics, in display order; add-on categories follow."""
    data = json.loads(
        importlib.resources.files("uim.data")
        .joinpath("categories.json")
        .read_text(encoding="utf-8")
    )
    names = {cat["name"] for cat in data}
    used = [s.category for s in _registry().values()]
    candidates = [*(c for a in addons() for c in a.categories), *({"name": n} for n in used)]
    for cat in candidates:
        if cat["name"] in used and cat["name"] not in names:
            names.add(cat["name"])
            data.append({"icon": _ADDON_ICON, **cat})
    for cat in data:
        cat["metrics"] = [s.id for s in _registry().values() if s.category == cat["name"]]
    return data
