"""The Meter History integration."""

from __future__ import annotations

from collections.abc import Callable

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, SIGNAL_METERS_UPDATED
from .core.meter_service import MeterService
from .core.models import Meter
from .core.tariff_service import TariffService
from .panel import async_register_panel, async_unregister_panel
from .runtime import MeterHistoryRuntime
from .statistics_writer import StatisticsWriter
from .store import MeterStore
from .websocket_api import async_register_websocket_commands

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]

type MeterHistoryConfigEntry = ConfigEntry[MeterHistoryRuntime]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """
    Register the websocket commands once, since they cannot be removed.
    """
    async_register_websocket_commands(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: MeterHistoryConfigEntry) -> bool:
    """
    Load stored meters, rebuild their statistics, set up the sensors and register the sidebar panel.
    """
    writer = StatisticsWriter(hass)
    store = MeterStore(hass, _create_save_listener(hass, writer))
    await store.async_load()
    writer.async_sync(store.meters)
    entry.runtime_data = MeterHistoryRuntime(MeterService(store), TariffService(store))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await async_register_panel(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: MeterHistoryConfigEntry) -> bool:
    """
    Unload the sensors and remove the sidebar panel.
    """
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        async_unregister_panel(hass)
    return unloaded


def _create_save_listener(
    hass: HomeAssistant, writer: StatisticsWriter
) -> Callable[[list[Meter]], None]:
    """
    Return a listener that rebuilds statistics and notifies the sensors after each save.
    """

    @callback
    def _async_on_saved(meters: list[Meter]) -> None:
        writer.async_sync(meters)
        async_dispatcher_send(hass, SIGNAL_METERS_UPDATED)

    return _async_on_saved
