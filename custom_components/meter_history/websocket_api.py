"""Admin websocket API for the Meter History integration."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .core.errors import MeterHistoryError
from .core.models import (
    BaseFee,
    BaseFeePeriod,
    GasFactor,
    Meter,
    MeterSwap,
    MeterType,
    PriceEntry,
    Reading,
)
from .core.consumption import latest_meter_value
from .core.key_figures import calculate_key_figures
from .core.monthly import monthly_comparison
from .runtime import MeterHistoryRuntime

type _Handler = Callable[[MeterHistoryRuntime, dict[str, Any]], Awaitable[dict[str, Any] | None]]
type _WsHandler = Callable[[HomeAssistant, websocket_api.ActiveConnection, dict[str, Any]], Awaitable[None]]

_METER_ID = {vol.Required("meter_id"): str}
_METER_FIELDS = {
    vol.Required("name"): str,
    vol.Optional("meter_number"): vol.Any(str, None),
    vol.Required("costs_enabled"): bool,
}
_READING_FIELDS = {vol.Required("date"): cv.date, vol.Required("value"): vol.Coerce(float)}
_SWAP_FIELDS = {
    vol.Required("date"): cv.date,
    vol.Required("old_final"): vol.Coerce(float),
    vol.Required("new_start"): vol.Coerce(float),
}
_GAS_FACTOR_FIELDS = {
    vol.Required("valid_from"): cv.date,
    vol.Required("calorific_value"): vol.Coerce(float),
    vol.Required("z_number"): vol.Coerce(float),
}
_PRICE_FIELDS = {
    vol.Required("plan_name"): str,
    vol.Required("valid_from"): cv.date,
    vol.Required("unit_price"): vol.Coerce(float),
    vol.Required("base_fee"): vol.Coerce(float),
    vol.Optional("base_fee_period", default=BaseFeePeriod.MONTH.value): vol.Coerce(BaseFeePeriod),
}


def async_register_websocket_commands(hass: HomeAssistant) -> None:
    """
    Register all Meter History websocket commands.
    """
    for command in _COMMANDS:
        websocket_api.async_register_command(hass, command)


def _command(command_type: str, schema: dict[Any, Any]) -> Callable[[_Handler], _WsHandler]:
    """
    Wrap a service handler as an admin-only websocket command with shared error handling.
    """

    def decorator(handler: _Handler) -> _WsHandler:
        @websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/{command_type}", **schema})
        @websocket_api.require_admin
        @websocket_api.async_response
        async def wrapper(
            hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
        ) -> None:
            runtime = _get_runtime(hass, connection, msg)
            if runtime is None:
                return
            try:
                result = await handler(runtime, msg)
            except MeterHistoryError as err:
                connection.send_error(msg["id"], err.code, err.message)
                return
            connection.send_result(msg["id"], result)

        return wrapper

    return decorator


def _get_runtime(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> MeterHistoryRuntime | None:
    """
    Return the services of the loaded config entry, or send an error when none is loaded.
    """
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "Meter History is not loaded.")
        return None
    return entries[0].runtime_data


@_command("meters/list", {})
async def _list_meters(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Return all meters with all of their entries, their latest value, monthly values and key figures.
    """
    today = dt_util.now().date()
    return {"meters": [_meter_with_derived_data(meter, today) for meter in runtime.meters.list_meters()]}


def _meter_with_derived_data(meter: Meter, today: date) -> dict[str, Any]:
    """
    Serialise a meter and add its latest value, the monthly year comparison and its key figures.
    """
    latest = latest_meter_value(meter)
    summary = {"date": latest.day.isoformat(), "value": latest.value} if latest else None
    monthly = {
        metric: {str(year): months for year, months in years.items()}
        for metric, years in monthly_comparison(meter).items()
    }
    key_figures = calculate_key_figures(meter, today).to_dict()
    return {**meter.to_dict(), "latest": summary, "monthly": monthly, "key_figures": key_figures}


@_command("meters/create", {vol.Required("meter_type"): vol.Coerce(MeterType), **_METER_FIELDS})
async def _create_meter(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Create a meter.
    """
    meter = await runtime.meters.async_create_meter(
        msg["name"], msg["meter_type"], msg.get("meter_number"), msg["costs_enabled"]
    )
    return meter.to_dict()


@_command("meters/update", {**_METER_ID, **_METER_FIELDS})
async def _update_meter(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Update the editable fields of a meter.
    """
    meter = await runtime.meters.async_update_meter(
        msg["meter_id"], msg["name"], msg.get("meter_number"), msg["costs_enabled"]
    )
    return meter.to_dict()


@_command("meters/delete", _METER_ID)
async def _delete_meter(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> None:
    """
    Delete a meter.
    """
    await runtime.meters.async_delete_meter(msg["meter_id"])


@_command("readings/create", {**_METER_ID, **_READING_FIELDS})
async def _create_reading(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Add a reading to a meter.
    """
    reading = await runtime.meters.async_add_reading(msg["meter_id"], msg["date"], msg["value"])
    return reading.to_dict()


@_command("readings/update", {**_METER_ID, vol.Required("reading_id"): str, **_READING_FIELDS})
async def _update_reading(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Replace a reading of a meter.
    """
    reading = Reading(msg["reading_id"], msg["date"], msg["value"])
    return (await runtime.meters.async_update_reading(msg["meter_id"], reading)).to_dict()


@_command("readings/delete", {**_METER_ID, vol.Required("reading_id"): str})
async def _delete_reading(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> None:
    """
    Remove a reading from a meter.
    """
    await runtime.meters.async_delete_reading(msg["meter_id"], msg["reading_id"])


@_command(
    "readings/import",
    {**_METER_ID, vol.Required("readings"): [vol.Schema(_READING_FIELDS)]},
)
async def _import_readings(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Import many readings into a meter at once.
    """
    items = [(item["date"], item["value"]) for item in msg["readings"]]
    result = await runtime.meters.async_import_readings(msg["meter_id"], items)
    return {"imported": result.imported, "skipped": result.skipped}


@_command("swaps/create", {**_METER_ID, **_SWAP_FIELDS})
async def _create_swap(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Add a meter swap to a meter.
    """
    swap = await runtime.meters.async_add_swap(
        msg["meter_id"], msg["date"], msg["old_final"], msg["new_start"]
    )
    return swap.to_dict()


@_command("swaps/update", {**_METER_ID, vol.Required("swap_id"): str, **_SWAP_FIELDS})
async def _update_swap(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Replace a meter swap of a meter.
    """
    swap = MeterSwap(msg["swap_id"], msg["date"], msg["old_final"], msg["new_start"])
    return (await runtime.meters.async_update_swap(msg["meter_id"], swap)).to_dict()


@_command("swaps/delete", {**_METER_ID, vol.Required("swap_id"): str})
async def _delete_swap(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> None:
    """
    Remove a meter swap from a meter.
    """
    await runtime.meters.async_delete_swap(msg["meter_id"], msg["swap_id"])


@_command("gas_factors/create", {**_METER_ID, **_GAS_FACTOR_FIELDS})
async def _create_gas_factor(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Add a gas factor to a gas meter.
    """
    factor = GasFactor.create(msg["valid_from"], msg["calorific_value"], msg["z_number"])
    return (await runtime.tariffs.async_add_gas_factor(msg["meter_id"], factor)).to_dict()


@_command("gas_factors/update", {**_METER_ID, vol.Required("factor_id"): str, **_GAS_FACTOR_FIELDS})
async def _update_gas_factor(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Replace a gas factor of a gas meter.
    """
    factor = GasFactor(msg["factor_id"], msg["valid_from"], msg["calorific_value"], msg["z_number"])
    return (await runtime.tariffs.async_update_gas_factor(msg["meter_id"], factor)).to_dict()


@_command("gas_factors/delete", {**_METER_ID, vol.Required("factor_id"): str})
async def _delete_gas_factor(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> None:
    """
    Remove a gas factor from a gas meter.
    """
    await runtime.tariffs.async_delete_gas_factor(msg["meter_id"], msg["factor_id"])


@_command("prices/create", {**_METER_ID, **_PRICE_FIELDS})
async def _create_price(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Add a price entry to a meter.
    """
    price = PriceEntry.create(msg["plan_name"], msg["valid_from"], msg["unit_price"], _base_fee(msg))
    return (await runtime.tariffs.async_add_price(msg["meter_id"], price)).to_dict()


@_command("prices/update", {**_METER_ID, vol.Required("price_id"): str, **_PRICE_FIELDS})
async def _update_price(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> dict[str, Any]:
    """
    Replace a price entry of a meter.
    """
    price = PriceEntry(
        msg["price_id"], msg["plan_name"], msg["valid_from"], msg["unit_price"], _base_fee(msg)
    )
    return (await runtime.tariffs.async_update_price(msg["meter_id"], price)).to_dict()


def _base_fee(msg: dict[str, Any]) -> BaseFee:
    """
    Build the base fee of a price message.
    """
    return BaseFee(msg["base_fee"], msg["base_fee_period"])


@_command("prices/delete", {**_METER_ID, vol.Required("price_id"): str})
async def _delete_price(runtime: MeterHistoryRuntime, msg: dict[str, Any]) -> None:
    """
    Remove a price entry from a meter.
    """
    await runtime.tariffs.async_delete_price(msg["meter_id"], msg["price_id"])


_COMMANDS = [
    _list_meters,
    _create_meter,
    _update_meter,
    _delete_meter,
    _create_reading,
    _update_reading,
    _delete_reading,
    _import_readings,
    _create_swap,
    _update_swap,
    _delete_swap,
    _create_gas_factor,
    _update_gas_factor,
    _delete_gas_factor,
    _create_price,
    _update_price,
    _delete_price,
]
