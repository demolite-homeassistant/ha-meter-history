"""Behaviour tests for the key figures of a meter."""

from __future__ import annotations

import math
import unittest
from calendar import monthrange
from collections.abc import Callable
from datetime import date

from core.consumption import next_month
from core.key_figures import calculate_key_figures
from core.models import BaseFee, BaseFeePeriod, GasFactor, Meter, MeterType, PriceEntry, Reading

TODAY = date(2026, 12, 1)


def meter_with_months(
    start: date,
    amounts: list[float],
    meter_type: MeterType = MeterType.WATER,
    costs_enabled: bool = False,
) -> Meter:
    """
    Create a meter with a reading on each first of a month, consuming the given amount per month.
    """
    meter = Meter("m", "Meter", meter_type, costs_enabled=costs_enabled)
    day, value = start, 0.0
    meter.readings = [Reading("r0", day, value)]
    for index, amount in enumerate(amounts, start=1):
        day, value = next_month(day), value + amount
        meter.readings.append(Reading(f"r{index}", day, value))
    return meter


def per_day_amounts(start: date, count: int, per_day: Callable[[int], float]) -> list[float]:
    """
    Return monthly amounts from a use per day that depends on the calendar month.
    """
    amounts, day = [], start
    for _ in range(count):
        amounts.append(per_day(day.month) * monthrange(day.year, day.month)[1])
        day = next_month(day)
    return amounts


def seasonal_per_day(month: int) -> float:
    """
    Return a use per day that follows one sine wave over the year.
    """
    angle = 2 * math.pi * (month - 0.5) / 12
    return 10.0 + 4.0 * math.cos(angle) + 1.0 * math.sin(angle)


class LastMonthTests(unittest.TestCase):
    def test_meter_without_full_month_has_no_figures(self) -> None:
        figures = calculate_key_figures(meter_with_months(date(2026, 11, 3), [5.0]), TODAY)

        self.assertIsNone(figures.last_month)
        self.assertEqual({}, figures.metrics)

    def test_last_complete_month_ignores_running_month(self) -> None:
        meter = meter_with_months(date(2026, 9, 1), [10.0, 20.0])
        meter.readings.append(Reading("late", date(2026, 11, 15), 40.0))

        figures = calculate_key_figures(meter, TODAY)

        self.assertEqual((2026, 10), figures.last_month)

    def test_change_against_previous_month(self) -> None:
        figures = calculate_key_figures(meter_with_months(date(2026, 9, 1), [10.0, 12.0]), TODAY)

        comparison = figures.metrics["volume"].vs_previous_month
        self.assertEqual(12.0, comparison.value)
        self.assertEqual(20.0, comparison.change_percent)

    def test_change_against_same_month_last_year(self) -> None:
        amounts = [8.0] + [1.0] * 11 + [6.0]
        figures = calculate_key_figures(meter_with_months(date(2025, 10, 1), amounts), TODAY)

        comparison = figures.metrics["volume"].vs_last_year
        self.assertEqual(6.0, comparison.value)
        self.assertEqual(-25.0, comparison.change_percent)

    def test_no_percent_when_previous_value_is_zero_or_missing(self) -> None:
        figures = calculate_key_figures(meter_with_months(date(2026, 9, 1), [0.0, 5.0]), TODAY)

        volume = figures.metrics["volume"]
        self.assertIsNone(volume.vs_previous_month.change_percent)
        self.assertIsNone(volume.vs_last_year.change_percent)
        self.assertEqual(5.0, volume.vs_last_year.value)

    def test_metric_without_value_in_last_month_shows_nothing(self) -> None:
        gas = meter_with_months(date(2026, 9, 1), [10.0, 10.0], MeterType.GAS)
        gas.gas_factors = [GasFactor("f", date(2026, 11, 2), 10.0, 1.0)]

        figures = calculate_key_figures(gas, TODAY)

        self.assertEqual((2026, 10), figures.last_month)
        self.assertIsNone(figures.metrics["energy"].vs_previous_month.value)
        self.assertEqual(10.0, figures.metrics["volume"].vs_previous_month.value)


class RollingYearTests(unittest.TestCase):
    def test_sum_of_last_twelve_months_against_twelve_before(self) -> None:
        amounts = [2.0] * 12 + [3.0] * 12
        figures = calculate_key_figures(meter_with_months(date(2024, 11, 1), amounts), TODAY)

        rolling = figures.metrics["volume"].rolling_year
        self.assertEqual(36.0, rolling.value)
        self.assertEqual(50.0, rolling.change_percent)

    def test_incomplete_year_has_no_value(self) -> None:
        figures = calculate_key_figures(meter_with_months(date(2026, 1, 1), [1.0] * 11), TODAY)

        self.assertIsNone(figures.metrics["volume"].rolling_year.value)


class ForecastTests(unittest.TestCase):
    def test_needs_twelve_complete_months(self) -> None:
        figures = calculate_key_figures(meter_with_months(date(2026, 1, 1), [1.0] * 11), TODAY)

        self.assertIsNone(figures.metrics["volume"].forecast.value)

    def test_seasonal_use_is_forecast_for_remaining_months(self) -> None:
        start = date(2024, 1, 1)
        amounts = per_day_amounts(start, 34, seasonal_per_day)
        figures = calculate_key_figures(meter_with_months(start, amounts), TODAY)

        expected = sum(per_day_amounts(date(2026, 1, 1), 12, seasonal_per_day))
        self.assertAlmostEqual(expected, figures.metrics["volume"].forecast.value, places=3)

    def test_forecast_keeps_actual_months_of_current_year(self) -> None:
        start = date(2025, 1, 1)
        amounts = per_day_amounts(start, 23, lambda _: 1.0)
        amounts[12] += 62.0
        figures = calculate_key_figures(meter_with_months(start, amounts), TODAY)

        actual_january_to_november = 334.0 + 62.0
        self.assertGreater(figures.metrics["volume"].forecast.value, actual_january_to_november)

    def test_forecast_compares_with_complete_last_year(self) -> None:
        start = date(2025, 1, 1)
        amounts = per_day_amounts(start, 23, lambda _: 1.0)
        figures = calculate_key_figures(meter_with_months(start, amounts), TODAY)

        forecast = figures.metrics["volume"].forecast
        self.assertAlmostEqual(365.0, forecast.value, places=3)
        self.assertEqual(0.0, forecast.change_percent)

    def test_fit_ignores_months_older_than_three_years(self) -> None:
        start = date(2020, 1, 1)
        old = per_day_amounts(start, 34, lambda _: 50.0)
        recent = per_day_amounts(date(2022, 11, 1), 37, lambda _: 1.0)
        figures = calculate_key_figures(meter_with_months(start, old + recent), TODAY)

        self.assertAlmostEqual(365.0, figures.metrics["volume"].forecast.value, places=3)

    def test_cost_forecast_uses_current_tariff(self) -> None:
        start = date(2025, 1, 1)
        water = meter_with_months(start, per_day_amounts(start, 23, lambda _: 1.0), costs_enabled=True)
        water.prices = [
            PriceEntry("old", "Old", date(2025, 1, 1), 1.0, BaseFee(0.0)),
            PriceEntry("new", "New", date(2026, 12, 2), 2.0, BaseFee(12.0)),
        ]

        figures = calculate_key_figures(water, TODAY)

        self.assertAlmostEqual(334.0 + 31 * 2.0 + 12.0, figures.metrics["cost"].forecast.value, places=3)

    def test_cost_forecast_needs_a_price(self) -> None:
        start = date(2025, 1, 1)
        water = meter_with_months(start, [1.0] * 23, costs_enabled=True)

        figures = calculate_key_figures(water, TODAY)

        self.assertIsNone(figures.metrics["cost"].forecast.value)


class CostSplitTests(unittest.TestCase):
    def test_split_of_last_month_for_gas(self) -> None:
        gas = meter_with_months(date(2026, 9, 1), [10.0, 10.0], MeterType.GAS, costs_enabled=True)
        gas.gas_factors = [GasFactor("f", date(2026, 9, 1), 10.0, 1.0)]
        gas.prices = [PriceEntry("p", "Gas", date(2026, 9, 1), 0.1, BaseFee(120.0, BaseFeePeriod.YEAR))]

        split = calculate_key_figures(gas, TODAY).metrics["cost"].cost_split

        self.assertEqual(10.0, split.base_fee)
        self.assertEqual(10.0, split.usage)
        self.assertEqual(0.2, split.effective_price)

    def test_only_cost_has_a_split(self) -> None:
        water = meter_with_months(date(2026, 9, 1), [10.0, 10.0], costs_enabled=True)
        water.prices = [PriceEntry("p", "Water", date(2026, 9, 1), 1.0, BaseFee(5.0))]

        figures = calculate_key_figures(water, TODAY)

        self.assertIsNone(figures.metrics["volume"].cost_split)
        self.assertEqual(15.0, figures.metrics["cost"].vs_previous_month.value)

    def test_no_split_without_price_in_last_month(self) -> None:
        water = meter_with_months(date(2026, 9, 1), [10.0, 10.0], costs_enabled=True)
        water.prices = [PriceEntry("p", "Water", date(2026, 11, 2), 1.0, BaseFee(5.0))]

        self.assertIsNone(calculate_key_figures(water, TODAY).metrics["cost"].cost_split)


class SerialisationTests(unittest.TestCase):
    def test_figures_serialise_with_month_text_and_nested_values(self) -> None:
        water = meter_with_months(date(2026, 9, 1), [10.0, 12.0], costs_enabled=True)
        water.prices = [PriceEntry("p", "Water", date(2026, 9, 1), 1.0, BaseFee(5.0))]

        data = calculate_key_figures(water, TODAY).to_dict()

        self.assertEqual("2026-10", data["last_month"])
        self.assertEqual({"value": 12.0, "change_percent": 20.0}, data["metrics"]["volume"]["vs_previous_month"])
        self.assertIsNone(data["metrics"]["volume"]["cost_split"])
        self.assertEqual({"base_fee": 5.0, "usage": 12.0, "effective_price": 1.41667}, data["metrics"]["cost"]["cost_split"])

    def test_meter_without_figures_serialises_empty(self) -> None:
        data = calculate_key_figures(meter_with_months(date(2026, 11, 3), []), TODAY).to_dict()

        self.assertEqual({"last_month": None, "metrics": {}}, data)


if __name__ == "__main__":
    unittest.main()
