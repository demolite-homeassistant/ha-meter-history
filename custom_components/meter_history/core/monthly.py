"""Monthly consumption per year for comparing years against each other."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from datetime import date

from .consumption import Interval, base_fee_charges, consumption_intervals, next_month
from .models import Meter, MeterType

type YearMonths = dict[int, list[float | None]]

_MONTHS = 12
_PRECISION = 4


def monthly_comparison(meter: Meter) -> dict[str, YearMonths]:
    """
    Return volume, energy and cost per calendar month and year, split by days across months.
    Energy is only included for gas meters and cost only when costs are enabled.
    """
    intervals = consumption_intervals(meter)
    comparison = {"volume": _spread(intervals, lambda interval: interval.volume)}
    if meter.meter_type is MeterType.GAS:
        comparison["energy"] = _spread(intervals, lambda interval: interval.energy)
    if meter.costs_enabled:
        comparison["cost"] = _with_base_fees(_spread(intervals, lambda interval: interval.cost), meter)
    return {metric: _rounded(years) for metric, years in comparison.items()}


def _spread(intervals: list[Interval], amount_of: Callable[[Interval], float | None]) -> YearMonths:
    """
    Distribute each interval amount over the months it covers, proportional to the days in each month.
    """
    years: YearMonths = {}
    for interval in intervals:
        amount = amount_of(interval)
        if amount is None:
            continue
        for year, month, share in _month_shares(interval.start, interval.end):
            _add(years, year, month, amount * share)
    return years


def _with_base_fees(years: YearMonths, meter: Meter) -> YearMonths:
    """
    Add each monthly base fee to the month it is charged in.
    """
    for day, amount in base_fee_charges(meter):
        _add(years, day.year, day.month, amount)
    return years


def _month_shares(start: date, end: date) -> Iterator[tuple[int, int, float]]:
    """
    Yield year, month and the fraction of days from start up to end that fall into that month.
    """
    total_days = (end - start).days
    cursor = start
    while cursor < end:
        segment_end = min(next_month(cursor), end)
        yield cursor.year, cursor.month, (segment_end - cursor).days / total_days
        cursor = segment_end


def _add(years: YearMonths, year: int, month: int, amount: float) -> None:
    """
    Add an amount to a month, creating the year with empty months when needed.
    """
    months = years.setdefault(year, [None] * _MONTHS)
    months[month - 1] = (months[month - 1] or 0.0) + amount


def _rounded(years: YearMonths) -> YearMonths:
    """
    Round all month values to remove floating point noise.
    """
    return {
        year: [None if value is None else round(value, _PRECISION) for value in months]
        for year, months in sorted(years.items())
    }
