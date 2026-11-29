"""Persistent storage for the Meter History integration."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import STORAGE_KEY, STORAGE_VERSION
from .core.models import Meter


class MeterStore:
    def __init__(self, hass: HomeAssistant, on_saved: Callable[[list[Meter]], None]) -> None:
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._on_saved = on_saved
        self._meters: list[Meter] = []

    @property
    def meters(self) -> list[Meter]:
        return self._meters

    async def async_load(self) -> None:
        """
        Load stored meters or start with an empty list.
        """
        data = await self._store.async_load() or {}
        self._meters = [Meter.from_dict(item) for item in data.get("meters", [])]

    async def async_save(self) -> None:
        """
        Persist the current meters and notify the listener.
        """
        await self._store.async_save({"meters": [meter.to_dict() for meter in self._meters]})
        self._on_saved(self._meters)
