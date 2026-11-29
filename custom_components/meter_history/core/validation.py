"""Validation rules for meters and their entries."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from datetime import date

from .errors import ValidationError
from .models import MeterSwap, Reading

READING_DECIMALS = 3
FACTOR_DECIMALS = 4
UNIT_PRICE_DECIMALS = 5
BASE_FEE_DECIMALS = 2
MAX_NAME_LENGTH = 100
_DECIMAL_TOLERANCE = 1e-6

type TimelineEntry = Reading | MeterSwap


def normalize_name(name: str, label: str = "Name") -> str:
    """
    Return the trimmed name or raise if it is empty or too long.
    """
    trimmed = name.strip()
    if not trimmed:
        raise ValidationError(f"{label} must not be empty.")
    if len(trimmed) > MAX_NAME_LENGTH:
        raise ValidationError(f"{label} must not exceed {MAX_NAME_LENGTH} characters.")
    return trimmed


def normalize_meter_number(meter_number: str | None) -> str | None:
    """
    Return the trimmed meter number, or None when it is missing or blank.
    """
    if meter_number is None:
        return None
    return meter_number.strip() or None


def validate_value(label: str, value: float, decimals: int = READING_DECIMALS) -> None:
    """
    Raise if a value is not finite, negative or has too many decimals.
    """
    if not math.isfinite(value):
        raise ValidationError(f"{label} must be a number.")
    if value < 0:
        raise ValidationError(f"{label} must not be negative.")
    if not _has_allowed_decimals(value, decimals):
        raise ValidationError(f"{label} must not have more than {decimals} decimals.")


def validate_positive(label: str, value: float, decimals: int) -> None:
    """
    Raise if a value is not greater than zero or fails the general value rules.
    """
    validate_value(label, value, decimals)
    if value == 0:
        raise ValidationError(f"{label} must be greater than zero.")


def ensure_unique_dates[T](entries: Iterable[T], date_of: Callable[[T], date]) -> None:
    """
    Raise if two entries share the same date.
    """
    seen: set[date] = set()
    for entry in entries:
        entry_date = date_of(entry)
        if entry_date in seen:
            raise ValidationError(f"There is already an entry on {entry_date.isoformat()}.")
        seen.add(entry_date)


def validate_timeline(readings: Iterable[Reading], swaps: Iterable[MeterSwap]) -> None:
    """
    Raise if dates repeat or a value drops below its predecessor without a swap in between.
    """
    entries = sorted([*readings, *swaps], key=lambda entry: entry.date)
    ensure_unique_dates(entries, lambda entry: entry.date)

    current_value: float | None = None
    for entry in entries:
        _ensure_not_below(entry, current_value)
        current_value = _value_after(entry)


def _has_allowed_decimals(value: float, decimals: int) -> bool:
    """
    Check whether the value fits into the allowed number of decimals.
    """
    scaled = value * 10**decimals
    return abs(scaled - round(scaled)) < _DECIMAL_TOLERANCE * max(1.0, abs(scaled))


def _ensure_not_below(entry: TimelineEntry, current_value: float | None) -> None:
    """
    Raise if the incoming value of the entry is lower than the current meter value.
    """
    if current_value is None:
        return

    incoming = _value_before(entry)
    if incoming < current_value:
        raise ValidationError(
            f"{_describe(entry)} on {entry.date.isoformat()} ({incoming:.3f}) "
            f"is lower than the previous value ({current_value:.3f})."
        )


def _value_before(entry: TimelineEntry) -> float:
    """
    Return the value the meter showed when the entry was taken.
    """
    return entry.value if isinstance(entry, Reading) else entry.old_final


def _value_after(entry: TimelineEntry) -> float:
    """
    Return the value the meter shows after the entry.
    """
    return entry.value if isinstance(entry, Reading) else entry.new_start


def _describe(entry: TimelineEntry) -> str:
    """
    Return a readable label for the entry type.
    """
    return "Reading" if isinstance(entry, Reading) else "Final reading of the swapped meter"
