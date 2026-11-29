"""Repository definition for meter persistence."""

from __future__ import annotations

from typing import Protocol

from .models import Meter


class MeterRepository(Protocol):
    @property
    def meters(self) -> list[Meter]: ...

    async def async_save(self) -> None:
        """
        Persist the current meters.
        """
        ...
