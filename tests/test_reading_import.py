"""Behaviour tests for importing many readings at once."""

from __future__ import annotations

import unittest
from datetime import date

from core.errors import ValidationError
from core.meter_service import ImportResult, MeterService
from core.models import Meter, MeterType

from .fakes import FakeMeterRepository


class ReadingImportTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.repository = FakeMeterRepository()
        self.service = MeterService(self.repository)
        self.meter: Meter = await self.service.async_create_meter("Gas", MeterType.GAS, None, False)
        self.repository.save_count = 0

    async def test_all_readings_are_imported_sorted_with_one_save(self) -> None:
        items = [(date(2021, 1, 1), 4325.134), (date(2020, 11, 1), 4156.566), (date(2020, 12, 1), 4224.917)]

        result = await self.service.async_import_readings(self.meter.id, items)

        self.assertEqual(ImportResult(3, 0), result)
        self.assertEqual([4156.566, 4224.917, 4325.134], [reading.value for reading in self.meter.readings])
        self.assertEqual(1, self.repository.save_count)

    async def test_exact_duplicates_are_skipped(self) -> None:
        await self.service.async_add_reading(self.meter.id, date(2020, 11, 1), 4156.566)

        result = await self.service.async_import_readings(
            self.meter.id, [(date(2020, 11, 1), 4156.566), (date(2020, 12, 1), 4224.917)]
        )

        self.assertEqual(ImportResult(1, 1), result)
        self.assertEqual(2, len(self.meter.readings))

    async def test_same_date_with_other_value_is_rejected(self) -> None:
        await self.service.async_add_reading(self.meter.id, date(2020, 11, 1), 4156.566)

        with self.assertRaises(ValidationError):
            await self.service.async_import_readings(self.meter.id, [(date(2020, 11, 1), 4156.0)])

    async def test_nothing_is_stored_when_one_reading_breaks_the_order(self) -> None:
        items = [(date(2020, 11, 1), 4156.566), (date(2020, 12, 1), 4000.0), (date(2021, 1, 1), 4325.134)]

        with self.assertRaises(ValidationError):
            await self.service.async_import_readings(self.meter.id, items)

        self.assertEqual([], self.meter.readings)
        self.assertEqual(0, self.repository.save_count)

    async def test_invalid_value_error_names_the_date(self) -> None:
        with self.assertRaisesRegex(ValidationError, "2020-11-01"):
            await self.service.async_import_readings(self.meter.id, [(date(2020, 11, 1), 1.2345)])

    async def test_only_duplicates_does_not_save(self) -> None:
        await self.service.async_add_reading(self.meter.id, date(2020, 11, 1), 1.0)
        self.repository.save_count = 0

        result = await self.service.async_import_readings(self.meter.id, [(date(2020, 11, 1), 1.0)])

        self.assertEqual(ImportResult(0, 1), result)
        self.assertEqual(0, self.repository.save_count)


if __name__ == "__main__":
    unittest.main()
