"""Latest reading sensors for Meter History meters."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfVolume
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import MeterHistoryConfigEntry
from .const import DOMAIN, SIGNAL_METERS_UPDATED
from .core.errors import NotFoundError
from .core.meter_service import MeterService
from .core.models import Meter, MeterType
from .core.consumption import LatestValue, latest_meter_value

_DEVICE_CLASSES = {MeterType.GAS: SensorDeviceClass.GAS, MeterType.WATER: SensorDeviceClass.WATER}
_MODELS = {MeterType.GAS: "Gas meter", MeterType.WATER: "Water meter"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MeterHistoryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """
    Create sensors for all meters and keep them in sync with meter changes.
    """
    manager = _SensorManager(hass, entry, async_add_entities)
    manager.async_sync()
    entry.async_on_unload(async_dispatcher_connect(hass, SIGNAL_METERS_UPDATED, manager.async_sync))


def _device_identifiers(meter_id: str) -> set[tuple[str, str]]:
    """
    Return the device registry identifiers of a meter.
    """
    return {(DOMAIN, meter_id)}


class _SensorManager:
    def __init__(
        self,
        hass: HomeAssistant,
        entry: MeterHistoryConfigEntry,
        async_add_entities: AddConfigEntryEntitiesCallback,
    ) -> None:
        self._entry = entry
        self._service = entry.runtime_data.meters
        self._devices = dr.async_get(hass)
        self._async_add_entities = async_add_entities
        self._sensors: dict[str, LatestReadingSensor] = {}

    @callback
    def async_sync(self) -> None:
        """
        Add sensors for new meters, refresh existing ones and remove devices of deleted meters.
        """
        meters = {meter.id: meter for meter in self._service.list_meters()}
        self._remove_stale_devices(meters)
        self._refresh_existing(meters)
        self._add_new(meters)

    def _remove_stale_devices(self, meters: dict[str, Meter]) -> None:
        """
        Remove devices whose meter no longer exists, which also removes their sensors.
        """
        for device in dr.async_entries_for_config_entry(self._devices, self._entry.entry_id):
            meter_ids = [identifier for domain, identifier in device.identifiers if domain == DOMAIN]
            if not any(meter_id in meters for meter_id in meter_ids):
                self._devices.async_remove_device(device.id)
        for meter_id in self._sensors.keys() - meters.keys():
            del self._sensors[meter_id]

    def _refresh_existing(self, meters: dict[str, Meter]) -> None:
        """
        Update device details and sensor states of known meters.
        """
        for meter_id, sensor in self._sensors.items():
            meter = meters[meter_id]
            device = self._devices.async_get_device(identifiers=_device_identifiers(meter_id))
            if device is not None:
                self._devices.async_update_device(
                    device.id, name=meter.name, serial_number=meter.meter_number
                )
            if sensor.hass is not None:
                sensor.async_write_ha_state()

    def _add_new(self, meters: dict[str, Meter]) -> None:
        """
        Create sensors for meters that do not have one yet.
        """
        new_sensors = [
            LatestReadingSensor(self._service, meter)
            for meter_id, meter in meters.items()
            if meter_id not in self._sensors
        ]
        for sensor in new_sensors:
            self._sensors[sensor.meter_id] = sensor
        if new_sensors:
            self._async_add_entities(new_sensors)


class LatestReadingSensor(SensorEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "latest_reading"
    _attr_native_unit_of_measurement = UnitOfVolume.CUBIC_METERS
    _attr_suggested_display_precision = 3
    _attr_should_poll = False

    def __init__(self, service: MeterService, meter: Meter) -> None:
        self._service = service
        self.meter_id = meter.id
        self._attr_unique_id = f"{meter.id}_latest_reading"
        self._attr_device_class = _DEVICE_CLASSES[meter.meter_type]
        self._attr_device_info = DeviceInfo(
            identifiers=_device_identifiers(meter.id),
            name=meter.name,
            model=_MODELS[meter.meter_type],
            serial_number=meter.meter_number,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def available(self) -> bool:
        return self._meter() is not None

    @property
    def native_value(self) -> float | None:
        latest = self._latest()
        return latest.value if latest else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meter = self._meter()
        latest = self._latest()
        return {
            "reading_date": latest.day.isoformat() if latest else None,
            "meter_number": meter.meter_number if meter else None,
        }

    def _meter(self) -> Meter | None:
        """
        Return the meter of this sensor, or None once it has been deleted.
        """
        try:
            return self._service.get_meter(self.meter_id)
        except NotFoundError:
            return None

    def _latest(self) -> LatestValue | None:
        """
        Return the latest value of the meter, or None without entries.
        """
        meter = self._meter()
        return latest_meter_value(meter) if meter else None
