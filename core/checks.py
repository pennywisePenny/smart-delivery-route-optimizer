"""Shared primitive validation rules."""
import math
import re


class ValidationError(ValueError):
    """A validation failure suitable for display to an operator."""


def identifier(value: str) -> None:
    """Validate a stable identifier used for graph vertices and roads."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", value):
        raise ValidationError("Use 1–100 letters, numbers, hyphens or underscores for an ID.")


def finite(value: float, label: str) -> None:
    """Reject booleans, non-numeric data and values outside float range."""
    try:
        valid = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValidationError(f"{label} must be a finite number.")


def weight(value: float) -> None:
    """Validate a non-negative road distance."""
    finite(value, "Road distance")
    if value < 0:
        raise ValidationError("Road distance cannot be negative.")
