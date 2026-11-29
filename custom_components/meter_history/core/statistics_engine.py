"""Calculation of volume, energy and cost statistics from meter entries."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from .consumption import Interval, base_fee_charges, consumption_intervals
from .models import Meter, MeterType

_SUM_PRECISION = 6


@dataclass(frozen=True, slots=True)
class StatisticPoint:
    day: date
    state: float
    sum: float


@dataclass(frozen=True, slots=True)
class MeterStatistics:
    volume: list[StatisticPoint]
    energy: list[StatisticPoint]
    cost: list[StatisticPoint]


def calculate_statistics(meter: Meter) -> MeterStatistics:
    """
    Calculate all statistic series of a meter from its entries.
    """
    intervals = consumption_intervals(meter)
    return MeterStatistics(
        volume=_volume_points(intervals),
        energy=_energy_points(intervals) if meter.meter_type is MeterType.GAS else [],
        cost=_cost_points(meter, intervals) if meter.costs_enabled else [],
    )


def _volume_points(intervals: list[Interval]) -> list[StatisticPoint]:
    """
    Return the volume series with the meter value as state.
    """
    points: list[StatisticPoint] = []
    total = 0.0
    for interval in intervals:
        total = _round(total + interval.volume)
        points.append(StatisticPoint(interval.end, interval.meter_value, total))
    return points


def _energy_points(intervals: list[Interval]) -> list[StatisticPoint]:
    """
    Return the energy series, skipping intervals without a gas factor.
    """
    return _cumulative_points(
        {interval.end: interval.energy for interval in intervals if interval.energy is not None}
    )


def _cost_points(meter: Meter, intervals: list[Interval]) -> list[StatisticPoint]:
    """
    Return the cost series combining consumption costs and monthly base fees.
    """
    costs: defaultdict[date, float] = defaultdict(float)
    for interval in intervals:
        if interval.cost is not None:
            costs[interval.end] += interval.cost
    for day, amount in base_fee_charges(meter):
        costs[day] += amount
    return _cumulative_points(costs)


def _cumulative_points(amounts: dict[date, float]) -> list[StatisticPoint]:
    """
    Return a running total series where the state equals the sum.
    """
    points: list[StatisticPoint] = []
    total = 0.0
    for day in sorted(amounts):
        total = _round(total + amounts[day])
        points.append(StatisticPoint(day, total, total))
    return points


def _round(value: float) -> float:
    """
    Round away floating point noise in running totals.
    """
    return round(value, _SUM_PRECISION)
