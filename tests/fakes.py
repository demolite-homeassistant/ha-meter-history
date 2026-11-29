"""Test doubles for the Meter History logic."""

from __future__ import annotations

from core.models import Meter


class FakeMeterRepository:
    def __init__(self) -> None:
        self._meters: list[Meter] = []
        self.save_count = 0

    @property
    def meters(self) -> list[Meter]:
        return self._meters

    async def async_save(self) -> None:
        """
        Count save calls instead of persisting.
        """
        self.save_count += 1
