"""Behaviour tests for managing gas factors and prices."""

from __future__ import annotations

import unittest
from datetime import date

from core.errors import NotFoundError, ValidationError
from core.meter_service import MeterService
from core.models import BaseFee, BaseFeePeriod, GasFactor, Meter, MeterType, PriceEntry
from core.tariff_service import TariffService

from .fakes import FakeMeterRepository


class TariffServiceTestBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.repository = FakeMeterRepository()
        self.meters = MeterService(self.repository)
        self.tariffs = TariffService(self.repository)

    async def create_meter(self, meter_type: MeterType = MeterType.GAS) -> Meter:
        """
        Create a meter of the given type for use in a test.
        """
        return await self.meters.async_create_meter("Meter", meter_type, None, True)


class GasFactorTests(TariffServiceTestBase):
    async def test_factors_are_stored_sorted_by_valid_from(self) -> None:
        meter = await self.create_meter()

        await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.95))
        await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2024, 1, 1), 11.1, 0.95))

        self.assertEqual(
            [date(2024, 1, 1), date(2025, 1, 1)],
            [factor.valid_from for factor in meter.gas_factors],
        )

    async def test_water_meter_rejects_gas_factor(self) -> None:
        meter = await self.create_meter(MeterType.WATER)

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.95))

    async def test_zero_calorific_value_is_rejected(self) -> None:
        meter = await self.create_meter()

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 0.0, 0.95))

    async def test_zero_z_number_is_rejected(self) -> None:
        meter = await self.create_meter()

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.0))

    async def test_four_decimals_are_accepted_five_rejected(self) -> None:
        meter = await self.create_meter()

        await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2345, 0.9512))
        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2026, 1, 1), 11.23456, 0.95))

        self.assertEqual(1, len(meter.gas_factors))

    async def test_duplicate_valid_from_is_rejected(self) -> None:
        meter = await self.create_meter()
        await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.95))

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.3, 0.95))

    async def test_factor_can_be_edited_and_deleted(self) -> None:
        meter = await self.create_meter()
        factor = await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.95))

        await self.tariffs.async_update_gas_factor(meter.id, GasFactor(factor.id, factor.valid_from, 11.4, 0.96))
        self.assertEqual(11.4, meter.gas_factors[0].calorific_value)

        await self.tariffs.async_delete_gas_factor(meter.id, factor.id)
        self.assertEqual([], meter.gas_factors)

    async def test_unknown_factor_raises_not_found(self) -> None:
        meter = await self.create_meter()

        with self.assertRaises(NotFoundError):
            await self.tariffs.async_delete_gas_factor(meter.id, "missing")


class PriceTests(TariffServiceTestBase):
    async def test_price_change_and_plan_switch_build_a_history(self) -> None:
        meter = await self.create_meter()

        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2024, 1, 1), 0.1, BaseFee(12.0)))
        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.12, BaseFee(12.5)))
        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Green", date(2026, 1, 1), 0.11, BaseFee(10.0)))

        self.assertEqual(["Basic", "Basic", "Green"], [price.plan_name for price in meter.prices])

    async def test_water_meter_accepts_prices(self) -> None:
        meter = await self.create_meter(MeterType.WATER)

        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Water", date(2025, 1, 1), 2.5, BaseFee(5.0)))

        self.assertEqual(1, len(meter.prices))

    async def test_plan_name_is_required_and_trimmed(self) -> None:
        meter = await self.create_meter()

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_price(meter.id, PriceEntry.create("  ", date(2025, 1, 1), 0.1, BaseFee(12.0)))
        price = await self.tariffs.async_add_price(meter.id, PriceEntry.create(" Basic ", date(2025, 1, 1), 0.1, BaseFee(12.0)))

        self.assertEqual("Basic", price.plan_name)

    async def test_zero_prices_are_accepted(self) -> None:
        meter = await self.create_meter()

        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Free", date(2025, 1, 1), 0.0, BaseFee(0.0)))

        self.assertEqual(1, len(meter.prices))

    async def test_negative_price_is_rejected(self) -> None:
        meter = await self.create_meter()

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), -0.1, BaseFee(12.0)))

    async def test_decimal_limits_for_price_and_base_fee(self) -> None:
        meter = await self.create_meter()

        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.10895, BaseFee(12.34)))
        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2026, 1, 1), 0.108955, BaseFee(12.0)))
        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2026, 1, 1), 0.1, BaseFee(12.345)))

        self.assertEqual(1, len(meter.prices))

    async def test_duplicate_valid_from_is_rejected(self) -> None:
        meter = await self.create_meter()
        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.1, BaseFee(12.0)))

        with self.assertRaises(ValidationError):
            await self.tariffs.async_add_price(meter.id, PriceEntry.create("Green", date(2025, 1, 1), 0.1, BaseFee(12.0)))

    async def test_price_can_be_edited_and_deleted(self) -> None:
        meter = await self.create_meter()
        price = await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.1, BaseFee(12.0)))

        await self.tariffs.async_update_price(meter.id, PriceEntry(price.id, "Basic", price.valid_from, 0.11, BaseFee(12.0)))
        self.assertEqual(0.11, meter.prices[0].unit_price)

        await self.tariffs.async_delete_price(meter.id, price.id)
        self.assertEqual([], meter.prices)

    async def test_prices_are_kept_when_costs_are_turned_off(self) -> None:
        meter = await self.create_meter()
        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.1, BaseFee(12.0)))

        await self.meters.async_update_meter(meter.id, meter.name, None, False)

        self.assertEqual(1, len(meter.prices))


class TariffSerialisationTests(TariffServiceTestBase):
    async def test_round_trip_keeps_factors_and_prices(self) -> None:
        meter = await self.create_meter()
        await self.tariffs.async_add_gas_factor(meter.id, GasFactor.create(date(2025, 1, 1), 11.2, 0.95))
        await self.tariffs.async_add_price(meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.1, BaseFee(12.0)))

        self.assertEqual(meter, Meter.from_dict(meter.to_dict()))

    async def test_round_trip_keeps_yearly_base_fee(self) -> None:
        meter = await self.create_meter()
        await self.tariffs.async_add_price(
            meter.id, PriceEntry.create("Basic", date(2025, 1, 1), 0.1, BaseFee(150.0, BaseFeePeriod.YEAR))
        )

        restored = Meter.from_dict(meter.to_dict())

        self.assertEqual(BaseFeePeriod.YEAR, restored.prices[0].base_fee.period)

    def test_stored_price_without_period_loads_as_monthly(self) -> None:
        stored = {
            "id": "a",
            "name": "Gas",
            "meter_type": "gas",
            "prices": [{"id": "p", "plan_name": "Basic", "valid_from": "2025-01-01", "unit_price": 0.1, "base_fee": 12.0}],
        }

        meter = Meter.from_dict(stored)

        self.assertEqual(BaseFee(12.0, BaseFeePeriod.MONTH), meter.prices[0].base_fee)

    def test_stored_meter_without_tariffs_still_loads(self) -> None:
        stored = {"id": "a", "name": "Gas", "meter_type": "gas", "readings": [], "swaps": []}

        meter = Meter.from_dict(stored)

        self.assertEqual([], meter.gas_factors)
        self.assertEqual([], meter.prices)


if __name__ == "__main__":
    unittest.main()
