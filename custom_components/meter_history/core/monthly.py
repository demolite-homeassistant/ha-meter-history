"""Monthly consumption, split by days across the months each interval covers."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date

from .consumption import (
    Interval,
    base_fee_charges,
    consumption_intervals,
    first_of_month_on_or_after,
    next_month,
)
from .models import Meter, MeterType

type Month = tuple[int, int]
type YearMonths = dict[int, list[float | None]]
type AmountOf = Callable[[Interval], float | None]

_MONTHS = 12
_PRECISION = 4


@dataclass(slots=True)
class _MonthAmounts:
    amounts: dict[Month, float] = field(default_factory=dict)
    unknown: set[Month] = field(default_factory=set)

    def add(self, month: Month, amount: float) -> None:
        """
        Add an amount to a month.
        """
        self.amounts[month] = self.amounts.get(month, 0.0) + amount


def monthly_comparison(meter: Meter) -> dict[str, YearMonths]:
    """
    Return volume, energy and cost per calendar month and year, split by days across months.
    Energy is only included for gas meters and cost only when costs are enabled.
    """
    return {metric: _by_year(amounts.amounts) for metric, amounts in _metric_amounts(meter).items()}


def complete_months(meter: Meter) -> dict[str, dict[Month, float]]:
    """
    Return the values of all complete months per metric.
    A month is complete when entries cover it fully and every interval touching it has a value for the metric.
    """
    covered = covered_months(meter)
    return {metric: _complete(amounts, covered) for metric, amounts in _metric_amounts(meter).items()}


def _complete(amounts: _MonthAmounts, covered: list[Month]) -> dict[Month, float]:
    """
    Return the rounded amounts of the covered months that have no unknown interval.
    """
    return {
        month: round(amounts.amounts.get(month, 0.0), _PRECISION)
        for month in covered
        if month not in amounts.unknown
    }


def covered_months(meter: Meter) -> list[Month]:
    """
    Return all months from the first to the last entry that are fully covered by entries, oldest first.
    """
    entry_dates = [entry.date for entry in [*meter.readings, *meter.swaps]]
    if not entry_dates:
        return []
    month_start = first_of_month_on_or_after(min(entry_dates))
    last_entry = max(entry_dates)
    months: list[Month] = []
    while next_month(month_start) <= last_entry:
        months.append((month_start.year, month_start.month))
        month_start = next_month(month_start)
    return months


def base_fees_by_month(meter: Meter) -> dict[Month, float]:
    """
    Return the base fee booked in each month.
    """
    fees: dict[Month, float] = {}
    for day, amount in base_fee_charges(meter):
        fees[(day.year, day.month)] = fees.get((day.year, day.month), 0.0) + amount
    return fees


def _metric_amounts(meter: Meter) -> dict[str, _MonthAmounts]:
    """
    Return the split month amounts of every metric available for the meter.
    """
    intervals = consumption_intervals(meter)
    metrics = {"volume": _spread(intervals, lambda interval: interval.volume)}
    if meter.meter_type is MeterType.GAS:
        metrics["energy"] = _spread(intervals, lambda interval: interval.energy)
    if meter.costs_enabled:
        metrics["cost"] = _with_base_fees(_spread(intervals, lambda interval: interval.cost), meter)
    return metrics


def _spread(intervals: list[Interval], amount_of: AmountOf) -> _MonthAmounts:
    """
    Distribute each interval amount over the months it covers, proportional to the days in each month.
    Months touched by an interval without an amount are marked as unknown.
    """
    result = _MonthAmounts()
    for interval in intervals:
        amount = amount_of(interval)
        for month, share in _month_shares(interval.start, interval.end):
            if amount is None:
                result.unknown.add(month)
            else:
                result.add(month, amount * share)
    return result


def _with_base_fees(amounts: _MonthAmounts, meter: Meter) -> _MonthAmounts:
    """
    Add each monthly base fee to the month it is charged in.
    """
    for month, fee in base_fees_by_month(meter).items():
        amounts.add(month, fee)
    return amounts


def _month_shares(start: date, end: date) -> Iterator[tuple[Month, float]]:
    """
    Yield each month and the fraction of days from start up to end that fall into that month.
    """
    total_days = (end - start).days
    cursor = start
    while cursor < end:
        segment_end = min(next_month(cursor), end)
        yield (cursor.year, cursor.month), (segment_end - cursor).days / total_days
        cursor = segment_end


def _by_year(amounts: dict[Month, float]) -> YearMonths:
    """
    Arrange month amounts into twelve rounded values per year, with None for months without data.
    """
    years: YearMonths = {}
    for (year, month), amount in sorted(amounts.items()):
        years.setdefault(year, [None] * _MONTHS)[month - 1] = round(amount, _PRECISION)
    return years

