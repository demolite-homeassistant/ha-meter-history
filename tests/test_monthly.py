"""Behaviour tests for the monthly year comparison."""

from __future__ import annotations

import unittest
from datetime import date

from core.models import BaseFee, GasFactor, Meter, MeterSwap, MeterType, PriceEntry, Reading
from core.monthly import complete_months, monthly_comparison


def reading(day: date, value: float) -> Reading:
    """
    Create a reading with a fixed id.
    """
    return Reading(f"r{day.isoformat()}", day, value)


def meter(meter_type: MeterType = MeterType.GAS, costs_enabled: bool = False) -> Meter:
    """
    Create an empty meter.
    """
    return Meter("m", "Meter", meter_type, costs_enabled=costs_enabled)


class MonthlyVolumeTests(unittest.TestCase):
    def test_reading_on_first_belongs_to_previous_month(self) -> None:
        gas = meter()
        gas.readings = [reading(date(2021, 1, 1), 100.0), reading(date(2021, 2, 1), 131.0)]

        months = monthly_comparison(gas)["volume"][2021]

        self.assertEqual(31.0, months[0])
        self.assertEqual([None] * 11, months[1:])

    def test_late_reading_is_split_by_days(self) -> None:
        gas = meter()
        gas.readings = [reading(date(2026, 1, 1), 0.0), reading(date(2026, 2, 4), 34.0)]

        months = monthly_comparison(gas)["volume"][2026]

        self.assertEqual(31.0, months[0])
        self.assertEqual(3.0, months[1])

    def test_interval_across_year_end_is_split_into_both_years(self) -> None:
        gas = meter()
        gas.readings = [reading(date(2021, 12, 1), 0.0), reading(date(2022, 2, 1), 62.0)]

        volume = monthly_comparison(gas)["volume"]

        self.assertEqual(31.0, volume[2021][11])
        self.assertEqual(31.0, volume[2022][0])

    def test_months_without_data_are_gaps(self) -> None:
        gas = meter()
        gas.readings = [reading(date(2021, 3, 1), 0.0), reading(date(2021, 4, 1), 5.0)]

        months = monthly_comparison(gas)["volume"][2021]

        self.assertIsNone(months[0])
        self.assertEqual(5.0, months[2])

    def test_swap_consumption_counts_both_meters(self) -> None:
        water = meter(MeterType.WATER)
        water.readings = [reading(date(2024, 1, 1), 100.0), reading(date(2024, 3, 1), 4.0)]
        water.swaps = [MeterSwap("s", date(2024, 2, 1), 106.0, 0.0)]

        months = monthly_comparison(water)["volume"][2024]

        self.assertEqual([6.0, 4.0], months[:2])

    def test_meter_without_intervals_has_empty_comparison(self) -> None:
        gas = meter()
        gas.readings = [reading(date(2021, 1, 1), 100.0)]

        self.assertEqual({"volume": {}, "energy": {}}, monthly_comparison(gas))


class MonthlyEnergyAndCostTests(unittest.TestCase):
    def test_water_meter_has_no_energy_and_costs_off_has_no_cost(self) -> None:
        self.assertEqual({"volume": {}}, monthly_comparison(meter(MeterType.WATER)))

    def test_energy_only_where_a_factor_exists(self) -> None:
        gas = meter()
        gas.gas_factors = [GasFactor("f", date(2021, 2, 1), 10.0, 1.0)]
        gas.readings = [
            reading(date(2021, 1, 1), 0.0),
            reading(date(2021, 2, 1), 10.0),
            reading(date(2021, 3, 1), 20.0),
        ]

        energy = monthly_comparison(gas)["energy"][2021]

        self.assertEqual(100.0, energy[0])
        self.assertEqual(100.0, energy[1])

    def test_cost_combines_split_consumption_and_base_fee(self) -> None:
        water = meter(MeterType.WATER, costs_enabled=True)
        water.prices = [PriceEntry("p", "W", date(2024, 1, 1), 2.0, BaseFee(5.0))]
        water.readings = [reading(date(2024, 1, 1), 0.0), reading(date(2024, 2, 1), 3.0)]

        cost = monthly_comparison(water)["cost"][2024]

        self.assertEqual(11.0, cost[0])
        self.assertEqual(5.0, cost[1])


class CompleteMonthTests(unittest.TestCase):
    def test_partly_covered_first_and_last_month_are_not_complete(self) -> None:
        water = meter(MeterType.WATER)
        water.readings = [reading(date(2024, 1, 15), 0.0), reading(date(2024, 4, 10), 86.0)]

        months = complete_months(water)["volume"]

        self.assertEqual([(2024, 2), (2024, 3)], list(months))

    def test_month_touched_by_interval_without_energy_is_not_complete(self) -> None:
        gas = meter()
        gas.gas_factors = [GasFactor("f", date(2021, 3, 1), 10.0, 1.0)]
        gas.readings = [
            reading(date(2021, 1, 1), 0.0),
            reading(date(2021, 2, 15), 10.0),
            reading(date(2021, 4, 1), 20.0),
        ]

        months = complete_months(gas)

        self.assertEqual([(2021, 3)], list(months["energy"]))
        self.assertEqual(3, len(months["volume"]))


if __name__ == "__main__":
    unittest.main()
