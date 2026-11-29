"""Consumption intervals between meter entries with their energy and cost."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date

from .models import GasFactor, Meter, MeterSwap, MeterType, PriceEntry, Reading


@dataclass(frozen=True, slots=True)
class Interval:
    start: date
    end: date
    volume: float
    meter_value: float
    energy: float | None
    cost: float | None


@dataclass(frozen=True, slots=True)
class LatestValue:
    day: date
    value: float


def consumption_intervals(meter: Meter) -> list[Interval]:
    """
    Return the consumption between consecutive entries with energy and consumption cost where known.
    """
    entries = sorted([*meter.readings, *meter.swaps], key=lambda entry: entry.date)
    intervals: list[Interval] = []
    for previous, current in zip(entries, entries[1:]):
        volume = _values_of(current)[0] - _values_of(previous)[1]
        energy = _energy(meter, current.date, volume)
        intervals.append(
            Interval(
                start=previous.date,
                end=current.date,
                volume=volume,
                meter_value=_values_of(current)[1],
                energy=energy,
                cost=_consumption_cost(meter, current.date, volume, energy),
            )
        )
    return intervals


def base_fee_charges(meter: Meter) -> list[tuple[date, float]]:
    """
    Return the monthly base fee share booked on each first of a month up to the latest entry.
    """
    return [(day, _valid_at(meter.prices, day).base_fee.monthly_amount()) for day in _base_fee_days(meter)]


def latest_meter_value(meter: Meter) -> LatestValue | None:
    """
    Return the value the meter shows after its latest entry, or None without entries.
    """
    entries = [*meter.readings, *meter.swaps]
    if not entries:
        return None
    latest = max(entries, key=lambda entry: entry.date)
    return LatestValue(latest.date, _values_of(latest)[1])


def next_month(day: date) -> date:
    """
    Return the first day of the month after the given day.
    """
    return date(day.year + day.month // 12, day.month % 12 + 1, 1)


def _values_of(entry: Reading | MeterSwap) -> tuple[float, float]:
    """
    Return the meter value before and after the entry.
    """
    if isinstance(entry, Reading):
        return entry.value, entry.value
    return entry.old_final, entry.new_start


def _energy(meter: Meter, day: date, volume: float) -> float | None:
    """
    Return the energy of a gas volume using the factor valid on the given day, or None.
    """
    if meter.meter_type is not MeterType.GAS:
        return None
    factor = _valid_at(meter.gas_factors, day)
    return volume * factor.calorific_value * factor.z_number if factor else None


def _consumption_cost(meter: Meter, day: date, volume: float, energy: float | None) -> float | None:
    """
    Return the consumption cost using the price valid on the given day, or None when it cannot be priced.
    """
    quantity = energy if meter.meter_type is MeterType.GAS else volume
    price = _valid_at(meter.prices, day)
    if quantity is None or price is None:
        return None
    return quantity * price.unit_price


def _base_fee_days(meter: Meter) -> Iterator[date]:
    """
    Yield each first of a month from the base fee start up to the latest entry.
    """
    entry_dates = [entry.date for entry in [*meter.readings, *meter.swaps]]
    if not entry_dates or not meter.prices:
        return

    first_price = min(price.valid_from for price in meter.prices)
    day = _first_of_month_on_or_after(max(min(entry_dates), first_price))
    last_entry = max(entry_dates)
    while day <= last_entry:
        yield day
        day = next_month(day)


def _valid_at[T: (GasFactor, PriceEntry)](entries: Iterable[T], day: date) -> T | None:
    """
    Return the entry with the latest valid from date on or before the given day.
    """
    valid = [entry for entry in entries if entry.valid_from <= day]
    return max(valid, key=lambda entry: entry.valid_from, default=None)


def _first_of_month_on_or_after(day: date) -> date:
    """
    Return the given day if it is a first of a month, otherwise the next first of a month.
    """
    return day if day.day == 1 else next_month(day.replace(day=1))
