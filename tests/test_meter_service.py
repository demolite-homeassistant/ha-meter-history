"""Behaviour tests for managing meters, readings and meter swaps."""

from __future__ import annotations

import unittest
from datetime import date

from core.errors import NotFoundError, ValidationError
from core.meter_service import MeterService
from core.models import Meter, MeterSwap, MeterType, Reading

from .fakes import FakeMeterRepository


class MeterServiceTestBase(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.repository = FakeMeterRepository()
        self.service = MeterService(self.repository)

    async def create_gas_meter(self) -> Meter:
        """
        Create a gas meter for use in a test.
        """
        return await self.service.async_create_meter("Gas", MeterType.GAS, "G-1", True)


class MeterManagementTests(MeterServiceTestBase):
    async def test_created_meter_is_listed_and_saved(self) -> None:
        meter = await self.create_gas_meter()

        self.assertEqual([meter], self.service.list_meters())
        self.assertEqual(1, self.repository.save_count)

    async def test_meter_number_is_optional(self) -> None:
        meter = await self.service.async_create_meter("Water", MeterType.WATER, None, False)

        self.assertIsNone(meter.meter_number)

    async def test_blank_meter_number_is_stored_as_none(self) -> None:
        meter = await self.service.async_create_meter("Water", MeterType.WATER, "   ", False)

        self.assertIsNone(meter.meter_number)

    async def test_name_is_trimmed(self) -> None:
        meter = await self.service.async_create_meter("  Gas  ", MeterType.GAS, None, False)

        self.assertEqual("Gas", meter.name)

    async def test_empty_name_is_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            await self.service.async_create_meter("  ", MeterType.GAS, None, False)

        self.assertEqual([], self.service.list_meters())

    async def test_update_changes_fields_but_keeps_type(self) -> None:
        meter = await self.create_gas_meter()

        updated = await self.service.async_update_meter(meter.id, "Gas new", None, False)

        self.assertEqual("Gas new", updated.name)
        self.assertIsNone(updated.meter_number)
        self.assertFalse(updated.costs_enabled)
        self.assertEqual(MeterType.GAS, updated.meter_type)

    async def test_deleted_meter_is_gone(self) -> None:
        meter = await self.create_gas_meter()

        await self.service.async_delete_meter(meter.id)

        self.assertEqual([], self.service.list_meters())

    async def test_unknown_meter_raises_not_found(self) -> None:
        with self.assertRaises(NotFoundError):
            await self.service.async_delete_meter("missing")


class ReadingTests(MeterServiceTestBase):
    async def test_increasing_readings_are_accepted_and_sorted(self) -> None:
        meter = await self.create_gas_meter()

        await self.service.async_add_reading(meter.id, date(2026, 3, 1), 200.0)
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)

        self.assertEqual([100.0, 200.0], [reading.value for reading in meter.readings])

    async def test_equal_reading_is_accepted(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)

        await self.service.async_add_reading(meter.id, date(2026, 2, 1), 100.0)

        self.assertEqual(2, len(meter.readings))

    async def test_lower_reading_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 2, 1), 99.999)

        self.assertEqual(1, len(meter.readings))

    async def test_backdated_reading_above_later_value_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 3, 1), 100.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 2, 1), 150.0)

    async def test_second_entry_on_same_date_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 1, 1), 110.0)

    async def test_negative_value_is_rejected(self) -> None:
        meter = await self.create_gas_meter()

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 1, 1), -1.0)

    async def test_three_decimals_are_accepted(self) -> None:
        meter = await self.create_gas_meter()

        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 12345.678)

        self.assertEqual(1, len(meter.readings))

    async def test_four_decimals_are_rejected(self) -> None:
        meter = await self.create_gas_meter()

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 1, 1), 1.2345)

    async def test_typo_can_be_corrected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)
        typo = await self.service.async_add_reading(meter.id, date(2026, 2, 1), 1500.0)

        await self.service.async_update_reading(meter.id, Reading(typo.id, typo.date, 150.0))

        self.assertEqual([100.0, 150.0], [reading.value for reading in meter.readings])

    async def test_edit_that_breaks_later_reading_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        first = await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)
        await self.service.async_add_reading(meter.id, date(2026, 2, 1), 150.0)

        with self.assertRaises(ValidationError):
            await self.service.async_update_reading(meter.id, Reading(first.id, first.date, 160.0))

        self.assertEqual(100.0, meter.readings[0].value)

    async def test_reading_can_be_deleted(self) -> None:
        meter = await self.create_gas_meter()
        reading = await self.service.async_add_reading(meter.id, date(2026, 1, 1), 100.0)

        await self.service.async_delete_reading(meter.id, reading.id)

        self.assertEqual([], meter.readings)

    async def test_unknown_reading_raises_not_found(self) -> None:
        meter = await self.create_gas_meter()

        with self.assertRaises(NotFoundError):
            await self.service.async_delete_reading(meter.id, "missing")


class MeterSwapTests(MeterServiceTestBase):
    async def create_meter_with_swap(self) -> tuple[Meter, MeterSwap]:
        """
        Create a meter with a reading, a swap to a new meter and a reading on the new meter.
        """
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 1000.0)
        swap = await self.service.async_add_swap(meter.id, date(2026, 2, 1), 1050.0, 0.0)
        await self.service.async_add_reading(meter.id, date(2026, 3, 1), 40.0)
        return meter, swap

    async def test_swap_allows_lower_reading_afterwards(self) -> None:
        meter, _ = await self.create_meter_with_swap()

        self.assertEqual(2, len(meter.readings))
        self.assertEqual(1, len(meter.swaps))

    async def test_reading_below_swap_start_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_swap(meter.id, date(2026, 2, 1), 1050.0, 10.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_reading(meter.id, date(2026, 3, 1), 5.0)

    async def test_swap_final_below_previous_reading_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 1000.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_swap(meter.id, date(2026, 2, 1), 900.0, 0.0)

    async def test_swap_on_date_of_reading_is_rejected(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 1000.0)

        with self.assertRaises(ValidationError):
            await self.service.async_add_swap(meter.id, date(2026, 1, 1), 1000.0, 0.0)

    async def test_swap_can_be_edited(self) -> None:
        meter, swap = await self.create_meter_with_swap()

        await self.service.async_update_swap(meter.id, MeterSwap(swap.id, swap.date, 1060.0, 0.0))

        self.assertEqual(1060.0, meter.swaps[0].old_final)

    async def test_deleting_swap_that_readings_rely_on_is_rejected(self) -> None:
        meter, swap = await self.create_meter_with_swap()

        with self.assertRaises(ValidationError):
            await self.service.async_delete_swap(meter.id, swap.id)

        self.assertEqual(1, len(meter.swaps))

    async def test_unknown_swap_raises_not_found(self) -> None:
        meter = await self.create_gas_meter()

        with self.assertRaises(NotFoundError):
            await self.service.async_update_swap(meter.id, MeterSwap("missing", date(2026, 1, 1), 1.0, 0.0))


class SerialisationTests(MeterServiceTestBase):
    async def test_meter_round_trip_keeps_all_data(self) -> None:
        meter = await self.create_gas_meter()
        await self.service.async_add_reading(meter.id, date(2026, 1, 1), 1000.5)
        await self.service.async_add_swap(meter.id, date(2026, 2, 1), 1050.0, 0.0)

        restored = Meter.from_dict(meter.to_dict())

        self.assertEqual(meter, restored)


if __name__ == "__main__":
    unittest.main()
