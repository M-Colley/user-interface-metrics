"""
User Interface Metrics (UIM).

Computational evaluation of graphical user interfaces from screenshots and
web pages. UIM continues Aalto Interface Metrics (AIM,
https://github.com/aalto-ui/aim) by the User Interfaces group at Aalto
University.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("user-interface-metrics")
except PackageNotFoundError:  # running from a source checkout without installation
    __version__ = "0+unknown"

from uim.api import Evaluation, MetricResult, ResultValue, evaluate
from uim.common.constants import GUIType
from uim.registry import categories, get_metric, list_metrics

__all__ = [
    "Evaluation",
    "GUIType",
    "MetricResult",
    "ResultValue",
    "__version__",
    "categories",
    "evaluate",
    "get_metric",
    "list_metrics",
]
