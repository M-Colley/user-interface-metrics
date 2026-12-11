"""
Metric interface.

Every metric lives in ``uim/metrics/<id>/`` and consists of

* ``metadata.json``: name, description, category, references, and result
  definitions (see ``docs/contributing/adding-a-metric.md``), and
* ``<id>_<slug>.py``: a module that defines a ``Metric`` class implementing
  :class:`UIMMetricInterface`.

Derived from the AIM metric interface by Markku Laine (Aalto University).
"""

import abc
from collections.abc import Sequence
from typing import Any

from uim.common.constants import GUI_TYPE_DESKTOP

MetricValue = int | float | str | None


class UIMMetricInterface(metaclass=abc.ABCMeta):
    """Interface of a metric implementation."""

    @classmethod
    def __subclasshook__(cls, subclass):
        return (
            hasattr(subclass, "execute_metric")
            and callable(subclass.execute_metric)
            or NotImplemented
        )

    @abc.abstractmethod
    def execute_metric(
        self,
        gui_image: str,
        gui_type: int = GUI_TYPE_DESKTOP,
        gui_segments: dict[str, Any] | None = None,
        gui_url: str | None = None,
    ) -> Sequence[MetricValue] | None:
        """
        Execute the metric.

        Implementations are static or class methods. Metrics that analyse the
        rendered document additionally accept ``gui_dom`` (see
        :mod:`uim.capture`); the registry only passes keyword arguments that
        an implementation declares.

        Args:
            gui_image: GUI image (PNG) encoded in Base64

        Kwargs:
            gui_type: GUI type, desktop = 0 (default), mobile = 1
            gui_segments: GUI segments from :mod:`uim.segmentation` (defaults to None)
            gui_url: GUI URL (defaults to None)

        Returns:
            Results in the order defined in ``metadata.json``. Numbers are
            ``int`` or ``float``; images are PNG files encoded in Base64;
            ``None`` marks a result that is undefined for this input.
        """
        raise NotImplementedError
