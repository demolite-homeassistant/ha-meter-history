"""Behaviour tests for the statistics calculation."""

from __future__ import annotations

import unittest
from datetime import date

from core.models import BaseFee, BaseFeePeriod, GasFactor, Meter, MeterSwap, MeterType, PriceEntry, Reading
from core.consumption import LatestValue, latest_meter_value
from core.statistics_engine import StatisticPoint, calculate_statistics


def reading(day: date, value: float) -> Reading:
    """
    Create a reading with a fixed id.
    """
    return Reading(f"r{day.isoformat()}", day, value)


def gas_meter(costs_enabled: bool = True) -> Meter:
    """
    Create an empty gas meter.
    """
    return Meter("m", "Gas", MeterType.GAS, costs_enabled=costs_enabled)


def water_meter(costs_enabled: bool = True) -> Meter:
    """
    Create an empty water meter.
    """
    return Meter("w", "Water", MeterType.WATER, costs_enabled=costs_enabled)


def sums(points: list[StatisticPoint]) -> list[tuple[date, float]]:
    """
    Reduce points to day and sum for compact assertions.
    """
    return [(point.day, point.sum) for point in points]


class VolumeTests(unittest.TestCase):
    def test_meter_without_entries_has_no_statistics(self) -> None:
        statistics = calculate_statistics(gas_meter())

        self.assertEqual(([], [], []), (statistics.volume, statistics.energy, statistics.cost))

    def test_first_reading_is_baseline_only(self) -> None:
        meter = gas_meter()
        meter.readings = [reading(date(2020, 1, 15), 500.0)]

        self.assertEqual([], calculate_statistics(meter).volume)

    def test_consumption_is_booked_as_jump_on_reading_date(self) -> None:
        meter = gas_meter()
        meter.readings = [
            reading(date(2020, 1, 15), 500.0),
            reading(date(2020, 3, 10), 600.5),
            reading(date(2020, 6, 1), 650.5),
        ]

        volume = calculate_statistics(meter).volume

        self.assertEqual([(date(2020, 3, 10), 100.5), (date(2020, 6, 1), 150.5)], sums(volume))
        self.assertEqual([600.5, 650.5], [point.state for point in volume])

    def test_volume_is_calculated_without_factors_or_prices(self) -> None:
        meter = water_meter()
        meter.readings = [reading(date(2020, 1, 1), 10.0), reading(date(2020, 2, 1), 13.0)]

        statistics = calculate_statistics(meter)

        self.assertEqual([(date(2020, 2, 1), 3.0)], sums(statistics.volume))
        self.assertEqual([], statistics.cost)

    def test_sum_continues_across_meter_swap(self) -> None:
        meter = water_meter(costs_enabled=False)
        meter.readings = [reading(date(2024, 1, 1), 100.0), reading(date(2024, 4, 1), 5.0)]
        meter.swaps = [MeterSwap("s", date(2024, 2, 1), 120.0, 0.0)]

        volume = calculate_statistics(meter).volume

        self.assertEqual([(date(2024, 2, 1), 20.0), (date(2024, 4, 1), 25.0)], sums(volume))
        self.assertEqual([0.0, 5.0], [point.state for point in volume])

    def test_swap_as_first_entry_sets_baseline(self) -> None:
        meter = water_meter(costs_enabled=False)
        meter.swaps = [MeterSwap("s", date(2024, 2, 1), 120.0, 0.0)]
        meter.readings = [reading(date(2024, 3, 1), 4.0)]

        self.assertEqual([(date(2024, 3, 1), 4.0)], sums(calculate_statistics(meter).volume))


class EnergyTests(unittest.TestCase):
    def test_water_meter_has_no_energy(self) -> None:
        meter = water_meter()
        meter.readings = [reading(date(2024, 1, 1), 1.0), reading(date(2024, 2, 1), 2.0)]

        self.assertEqual([], calculate_statistics(meter).energy)

    def test_energy_uses_calorific_value_and_z_number(self) -> None:
        meter = gas_meter(costs_enabled=False)
        meter.gas_factors = [GasFactor("f", date(2024, 1, 1), 10.0, 0.9)]
        meter.readings = [reading(date(2024, 1, 1), 100.0), reading(date(2024, 2, 1), 200.0)]

        self.assertEqual([(date(2024, 2, 1), 900.0)], sums(calculate_statistics(meter).energy))

    def test_energy_uses_factor_valid_on_later_reading_date(self) -> None:
        meter = gas_meter(costs_enabled=False)
        meter.gas_factors = [
            GasFactor("f1", date(2024, 1, 1), 10.0, 1.0),
            GasFactor("f2", date(2024, 1, 20), 11.0, 1.0),
        ]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 1), 10.0)]

        self.assertEqual([(date(2024, 2, 1), 110.0)], sums(calculate_statistics(meter).energy))

    def test_intervals_before_first_factor_are_skipped(self) -> None:
        meter = gas_meter(costs_enabled=False)
        meter.gas_factors = [GasFactor("f", date(2024, 1, 1), 10.0, 1.0)]
        meter.readings = [
            reading(date(2020, 1, 1), 0.0),
            reading(date(2023, 1, 1), 100.0),
            reading(date(2024, 2, 1), 110.0),
        ]

        statistics = calculate_statistics(meter)

        self.assertEqual([(date(2024, 2, 1), 100.0)], sums(statistics.energy))
        self.assertEqual(110.0, statistics.volume[-1].sum)


class CostTests(unittest.TestCase):
    def test_costs_off_produces_no_cost_series(self) -> None:
        meter = gas_meter(costs_enabled=False)
        meter.gas_factors = [GasFactor("f", date(2024, 1, 1), 10.0, 1.0)]
        meter.prices = [PriceEntry("p", "Basic", date(2024, 1, 1), 0.1, BaseFee(10.0))]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 1), 10.0)]

        self.assertEqual([], calculate_statistics(meter).cost)

    def test_gas_cost_uses_kwh_and_includes_base_fees(self) -> None:
        meter = gas_meter()
        meter.gas_factors = [GasFactor("f", date(2024, 1, 1), 10.0, 1.0)]
        meter.prices = [PriceEntry("p", "Basic", date(2024, 1, 1), 0.1, BaseFee(10.0))]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 15), 10.0)]

        cost = calculate_statistics(meter).cost

        self.assertEqual(
            [(date(2024, 1, 1), 10.0), (date(2024, 2, 1), 20.0), (date(2024, 2, 15), 30.0)],
            sums(cost),
        )

    def test_gas_cost_needs_a_factor(self) -> None:
        meter = gas_meter()
        meter.prices = [PriceEntry("p", "Basic", date(2024, 1, 1), 0.1, BaseFee(0.0))]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 15), 10.0)]

        self.assertEqual([(date(2024, 1, 1), 0.0), (date(2024, 2, 1), 0.0)], sums(calculate_statistics(meter).cost))

    def test_water_cost_uses_volume(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 1, 1), 2.0, BaseFee(0.0))]
        meter.readings = [reading(date(2024, 1, 10), 0.0), reading(date(2024, 1, 20), 5.0)]

        self.assertEqual([(date(2024, 1, 20), 10.0)], sums(calculate_statistics(meter).cost))

    def test_price_valid_on_later_reading_date_is_used(self) -> None:
        meter = water_meter()
        meter.prices = [
            PriceEntry("p1", "Basic", date(2024, 1, 1), 1.0, BaseFee(0.0)),
            PriceEntry("p2", "Green", date(2024, 1, 15), 3.0, BaseFee(0.0)),
        ]
        meter.readings = [reading(date(2024, 1, 10), 0.0), reading(date(2024, 1, 20), 5.0)]

        self.assertEqual(15.0, calculate_statistics(meter).cost[-1].sum)

    def test_old_readings_without_price_get_no_cost(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 1, 1), 2.0, BaseFee(0.0))]
        meter.readings = [
            reading(date(2020, 1, 10), 0.0),
            reading(date(2023, 1, 10), 100.0),
            reading(date(2024, 1, 20), 105.0),
        ]

        statistics = calculate_statistics(meter)

        self.assertEqual(10.0, statistics.cost[-1].sum)
        self.assertEqual(105.0, statistics.volume[-1].sum)

    def test_base_fee_starts_after_first_reading_and_first_price(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 2, 10), 0.0, BaseFee(5.0))]
        meter.readings = [reading(date(2024, 1, 5), 0.0), reading(date(2024, 4, 15), 1.0)]

        fee_days = [day for day, _ in sums(calculate_statistics(meter).cost) if day.day == 1]

        self.assertEqual([date(2024, 3, 1), date(2024, 4, 1)], fee_days)

    def test_base_fee_stops_at_latest_entry(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 1, 1), 0.0, BaseFee(5.0))]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 3, 1), 1.0)]

        self.assertEqual(15.0, calculate_statistics(meter).cost[-1].sum)

    def test_base_fee_uses_price_valid_on_that_first(self) -> None:
        meter = water_meter()
        meter.prices = [
            PriceEntry("p1", "Basic", date(2024, 1, 1), 0.0, BaseFee(5.0)),
            PriceEntry("p2", "Green", date(2024, 2, 1), 0.0, BaseFee(8.0)),
        ]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 1), 1.0)]

        self.assertEqual([(date(2024, 1, 1), 5.0), (date(2024, 2, 1), 13.0)], sums(calculate_statistics(meter).cost))

    def test_base_fee_crosses_year_boundary(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 11, 1), 0.0, BaseFee(1.0))]
        meter.readings = [reading(date(2024, 11, 1), 0.0), reading(date(2025, 2, 1), 1.0)]

        fee_days = [day for day, _ in sums(calculate_statistics(meter).cost)]

        self.assertEqual([date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1), date(2025, 2, 1)], fee_days)


class YearlyBaseFeeTests(unittest.TestCase):
    def test_yearly_base_fee_is_booked_as_twelfth_each_month(self) -> None:
        meter = water_meter()
        meter.prices = [PriceEntry("p", "Water", date(2024, 1, 1), 0.0, BaseFee(120.0, BaseFeePeriod.YEAR))]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 3, 1), 1.0)]

        self.assertEqual(
            [(date(2024, 1, 1), 10.0), (date(2024, 2, 1), 20.0), (date(2024, 3, 1), 30.0)],
            sums(calculate_statistics(meter).cost),
        )

    def test_switch_from_monthly_to_yearly_fee(self) -> None:
        meter = water_meter()
        meter.prices = [
            PriceEntry("p1", "Old", date(2024, 1, 1), 0.0, BaseFee(5.0)),
            PriceEntry("p2", "New", date(2024, 2, 1), 0.0, BaseFee(60.0, BaseFeePeriod.YEAR)),
        ]
        meter.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 1), 1.0)]

        self.assertEqual(10.0, calculate_statistics(meter).cost[-1].sum)


class LatestValueTests(unittest.TestCase):
    def test_meter_without_entries_has_no_latest_value(self) -> None:
        self.assertIsNone(latest_meter_value(gas_meter()))

    def test_latest_reading_is_returned_regardless_of_order(self) -> None:
        meter = gas_meter()
        meter.readings = [reading(date(2024, 3, 1), 30.0), reading(date(2024, 1, 1), 10.0)]

        self.assertEqual(LatestValue(date(2024, 3, 1), 30.0), latest_meter_value(meter))

    def test_swap_as_latest_entry_returns_new_meter_start(self) -> None:
        meter = water_meter()
        meter.readings = [reading(date(2024, 1, 1), 100.0)]
        meter.swaps = [MeterSwap("s", date(2024, 2, 1), 120.0, 0.0)]

        self.assertEqual(LatestValue(date(2024, 2, 1), 0.0), latest_meter_value(meter))


if __name__ == "__main__":
    unittest.main()
