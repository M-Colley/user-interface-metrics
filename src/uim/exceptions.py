"""
Exceptions raised by UIM.
"""


class UIMError(Exception):
    """Base class for all UIM errors."""


class ValidationError(UIMError, ValueError):
    """Invalid user input, for example an image that is too small or a malformed URL."""


class UnknownMetricError(UIMError, KeyError):
    """The requested metric does not exist."""

    def __str__(self) -> str:  # KeyError quotes its message; keep it readable
        return str(self.args[0]) if self.args else "Unknown metric"


class MissingDependencyError(UIMError, ImportError):
    """An optional dependency that a metric or tool needs is not installed."""


class CaptureError(UIMError):
    """A web page could not be loaded or captured."""
