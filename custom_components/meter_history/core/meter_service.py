"""Use cases for managing meters, readings and meter swaps."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from .models import Meter, MeterSwap, MeterType, Reading, new_id
from .service_base import MeterServiceBase, remove_entry, replace_entry
from .validation import (
    normalize_meter_number,
    normalize_name,
    validate_timeline,
    validate_value,
)


@dataclass(frozen=True, slots=True)
class ImportResult:
    imported: int
    skipped: int


class MeterService(MeterServiceBase):
    def list_meters(self) -> list[Meter]:
        """
        Return all meters.
        """
        return list(self._repository.meters)

    async def async_create_meter(
        self,
        name: str,
        meter_type: MeterType,
        meter_number: str | None,
        costs_enabled: bool,
    ) -> Meter:
        """
        Create and persist a new meter.
        """
        meter = Meter(
            id=new_id(),
            name=normalize_name(name),
            meter_type=meter_type,
            meter_number=normalize_meter_number(meter_number),
            costs_enabled=costs_enabled,
        )
        self._repository.meters.append(meter)
        await self._repository.async_save()
        return meter

    async def async_update_meter(
        self,
        meter_id: str,
        name: str,
        meter_number: str | None,
        costs_enabled: bool,
    ) -> Meter:
        """
        Update the editable fields of a meter. The meter type stays unchanged.
        """
        meter = self.get_meter(meter_id)
        meter.name = normalize_name(name)
        meter.meter_number = normalize_meter_number(meter_number)
        meter.costs_enabled = costs_enabled
        await self._repository.async_save()
        return meter

    async def async_delete_meter(self, meter_id: str) -> None:
        """
        Delete a meter including all of its entries.
        """
        meter = self.get_meter(meter_id)
        self._repository.meters.remove(meter)
        await self._repository.async_save()

    async def async_add_reading(self, meter_id: str, reading_date: date, value: float) -> Reading:
        """
        Add a validated reading to a meter.
        """
        validate_value("Value", value)
        meter = self.get_meter(meter_id)
        reading = Reading(new_id(), reading_date, value)
        await self._async_apply(meter, [*meter.readings, reading], meter.swaps)
        return reading

    async def async_update_reading(self, meter_id: str, reading: Reading) -> Reading:
        """
        Replace an existing reading after validating the whole timeline.
        """
        validate_value("Value", reading.value)
        meter = self.get_meter(meter_id)
        readings = replace_entry(meter.readings, reading, "Reading")
        await self._async_apply(meter, readings, meter.swaps)
        return reading

    async def async_delete_reading(self, meter_id: str, reading_id: str) -> None:
        """
        Remove a reading after validating the remaining timeline.
        """
        meter = self.get_meter(meter_id)
        readings = remove_entry(meter.readings, reading_id, "Reading")
        await self._async_apply(meter, readings, meter.swaps)

    async def async_import_readings(
        self, meter_id: str, items: Iterable[tuple[date, float]]
    ) -> ImportResult:
        """
        Add many readings at once, skipping exact duplicates. Nothing is stored if any reading is invalid.
        """
        meter = self.get_meter(meter_id)
        existing = {(reading.date, reading.value) for reading in meter.readings}
        new_readings: list[Reading] = []
        skipped = 0
        for reading_date, value in items:
            if (reading_date, value) in existing:
                skipped += 1
                continue
            validate_value(f"Reading on {reading_date.isoformat()}", value)
            new_readings.append(Reading(new_id(), reading_date, value))

        if new_readings:
            await self._async_apply(meter, [*meter.readings, *new_readings], meter.swaps)
        return ImportResult(len(new_readings), skipped)

    async def async_add_swap(
        self,
        meter_id: str,
        swap_date: date,
        old_final: float,
        new_start: float,
    ) -> MeterSwap:
        """
        Add a validated meter swap to a meter.
        """
        _validate_swap_values(old_final, new_start)
        meter = self.get_meter(meter_id)
        swap = MeterSwap(new_id(), swap_date, old_final, new_start)
        await self._async_apply(meter, meter.readings, [*meter.swaps, swap])
        return swap

    async def async_update_swap(self, meter_id: str, swap: MeterSwap) -> MeterSwap:
        """
        Replace an existing meter swap after validating the whole timeline.
        """
        _validate_swap_values(swap.old_final, swap.new_start)
        meter = self.get_meter(meter_id)
        swaps = replace_entry(meter.swaps, swap, "Meter swap")
        await self._async_apply(meter, meter.readings, swaps)
        return swap

    async def async_delete_swap(self, meter_id: str, swap_id: str) -> None:
        """
        Remove a meter swap after validating the remaining timeline.
        """
        meter = self.get_meter(meter_id)
        swaps = remove_entry(meter.swaps, swap_id, "Meter swap")
        await self._async_apply(meter, meter.readings, swaps)

    async def _async_apply(
        self, meter: Meter, readings: list[Reading], swaps: list[MeterSwap]
    ) -> None:
        """
        Validate the candidate timeline, then store it sorted by date.
        """
        validate_timeline(readings, swaps)
        meter.readings = sorted(readings, key=lambda entry: entry.date)
        meter.swaps = sorted(swaps, key=lambda entry: entry.date)
        await self._repository.async_save()


def _validate_swap_values(old_final: float, new_start: float) -> None:
    """
    Validate both values of a meter swap.
    """
    validate_value("Final reading", old_final)
    validate_value("Start reading", new_start)
