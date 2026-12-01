"""Key figures comparing the last complete month and recent periods with earlier ones."""

from __future__ import annotations

from calendar import monthrange
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any

from .models import Meter, MeterType
from .monthly import Month, base_fees_by_month, complete_months, covered_months
from .seasonal_fit import SeasonalCurve, fit_seasonal_curve

_MONTHS_PER_YEAR = 12
_FIT_WINDOW_MONTHS = 36
_PRECISION = 4
_PERCENT_PRECISION = 1


@dataclass(frozen=True, slots=True)
class Comparison:
    value: float | None
    change_percent: float | None

    @classmethod
    def of(cls, value: float | None, previous: float | None) -> Comparison:
        """
        Create a comparison with the percent change against the previous value where it can be calculated.
        """
        if value is None or not previous:
            return cls(value, None)
        return cls(value, round((value - previous) / previous * 100, _PERCENT_PRECISION))


@dataclass(frozen=True, slots=True)
class CostSplit:
    base_fee: float
    usage: float
    effective_price: float | None


@dataclass(frozen=True, slots=True)
class KeyFigures:
    vs_previous_month: Comparison
    vs_last_year: Comparison
    rolling_year: Comparison
    forecast: Comparison
    cost_split: CostSplit | None = None


@dataclass(frozen=True, slots=True)
class MeterKeyFigures:
    last_month: Month | None
    metrics: dict[str, KeyFigures]

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the key figures for the websocket API, with the last month as year and month text.
        """
        last_month = f"{self.last_month[0]:04d}-{self.last_month[1]:02d}" if self.last_month else None
        metrics = {metric: asdict(figures) for metric, figures in self.metrics.items()}
        return {"last_month": last_month, "metrics": metrics}


@dataclass(frozen=True, slots=True)
class _Context:
    meter: Meter
    months: dict[str, dict[Month, float]]
    last: Month
    year: int


def calculate_key_figures(meter: Meter, today: date) -> MeterKeyFigures:
    """
    Return the key figures of every available metric, based on the last month fully covered by entries.
    """
    covered = covered_months(meter)
    if not covered:
        return MeterKeyFigures(None, {})
    context = _Context(meter, complete_months(meter), covered[-1], today.year)
    return MeterKeyFigures(context.last, {metric: _figures(context, metric) for metric in context.months})


def _figures(context: _Context, metric: str) -> KeyFigures:
    """
    Return the key figures of one metric.
    """
    values = context.months[metric]
    last = context.last
    return KeyFigures(
        vs_previous_month=Comparison.of(values.get(last), values.get(shift(last, -1))),
        vs_last_year=Comparison.of(values.get(last), values.get(shift(last, -_MONTHS_PER_YEAR))),
        rolling_year=Comparison.of(
            _sum_of(values, _months_back(last, 0)),
            _sum_of(values, _months_back(last, _MONTHS_PER_YEAR)),
        ),
        forecast=Comparison.of(
            _forecast(context, metric),
            _sum_of(values, _months_of_year(context.year - 1)),
        ),
        cost_split=_cost_split(context) if metric == "cost" else None,
    )


def _forecast(context: _Context, metric: str) -> float | None:
    """
    Return the forecast total of the current year: actual complete months plus estimates for all others.
    """
    estimate = _estimator(context, metric)
    if estimate is None:
        return None
    values = context.months[metric]
    total = sum(values[month] if month in values else estimate(month) for month in _months_of_year(context.year))
    return round(total, _PRECISION)


def _estimator(context: _Context, metric: str) -> Callable[[Month], float] | None:
    """
    Return a function estimating a month value from the seasonal curve, or None when no curve can be fitted.
    Cost is estimated from the priced quantity and the current tariff.
    """
    fitted_metric = _priced_metric(context.meter) if metric == "cost" else metric
    curve = fit_seasonal_curve(_daily_points(context.months[fitted_metric], context.last))
    if curve is None:
        return None
    if metric != "cost":
        return lambda month: _fitted_month(curve, month)
    if not context.meter.prices:
        return None
    tariff = max(context.meter.prices, key=lambda price: price.valid_from)
    return lambda month: _fitted_month(curve, month) * tariff.unit_price + tariff.base_fee.monthly_amount()


def _cost_split(context: _Context) -> CostSplit | None:
    """
    Return base fee, usage cost and effective unit price of the last complete month, or None without cost.
    """
    total = context.months["cost"].get(context.last)
    if total is None:
        return None
    base_fee = round(base_fees_by_month(context.meter).get(context.last, 0.0), _PRECISION)
    quantity = context.months[_priced_metric(context.meter)].get(context.last)
    effective_price = round(total / quantity, _PRECISION + 1) if quantity else None
    return CostSplit(base_fee, round(total - base_fee, _PRECISION), effective_price)


def _daily_points(values: dict[Month, float], last: Month) -> list[tuple[int, float]]:
    """
    Return calendar month and use per day of each complete month in the fit window ending with the last month.
    """
    window = _months_back(last, 0, _FIT_WINDOW_MONTHS)
    return [(month[1], values[month] / _days_in(month)) for month in window if month in values]


def _fitted_month(curve: SeasonalCurve, month: Month) -> float:
    """
    Return the fitted value of a whole month.
    """
    return curve.value(month[1]) * _days_in(month)


def _priced_metric(meter: Meter) -> str:
    """
    Return the metric prices apply to.
    """
    return "energy" if meter.meter_type is MeterType.GAS else "volume"


def _sum_of(values: dict[Month, float], months: Iterable[Month]) -> float | None:
    """
    Return the sum over the given months, or None when one of them is not complete.
    """
    selected = list(months)
    if any(month not in values for month in selected):
        return None
    return round(sum(values[month] for month in selected), _PRECISION)


def _months_back(last: Month, skip: int, count: int = _MONTHS_PER_YEAR) -> list[Month]:
    """
    Return count months ending skip months before the last month.
    """
    return [shift(last, -(skip + offset)) for offset in range(count)]


def _months_of_year(year: int) -> list[Month]:
    """
    Return all months of a calendar year.
    """
    return [(year, month) for month in range(1, _MONTHS_PER_YEAR + 1)]


def _days_in(month: Month) -> int:
    """
    Return the number of days of a month.
    """
    return monthrange(*month)[1]


def shift(month: Month, offset: int) -> Month:
    """
    Return the month the given number of months later, or earlier for negative offsets.
    """
    year, index = divmod(month[0] * _MONTHS_PER_YEAR + month[1] - 1 + offset, _MONTHS_PER_YEAR)
    return year, index + 1
