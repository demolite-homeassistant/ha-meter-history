"""Shared base for services that work on meters and their entry lists."""

from __future__ import annotations

from typing import Protocol

from .errors import NotFoundError
from .models import Meter
from .repository import MeterRepository


class _Entry(Protocol):
    id: str


class MeterServiceBase:
    def __init__(self, repository: MeterRepository) -> None:
        self._repository = repository

    def get_meter(self, meter_id: str) -> Meter:
        """
        Return the meter with the given id or raise if it does not exist.
        """
        for meter in self._repository.meters:
            if meter.id == meter_id:
                return meter
        raise NotFoundError("Meter not found.")


def replace_entry[T: _Entry](entries: list[T], replacement: T, label: str) -> list[T]:
    """
    Return a copy of the entries with the matching entry replaced.
    """
    _ensure_entry_exists(entries, replacement.id, label)
    return [replacement if entry.id == replacement.id else entry for entry in entries]


def remove_entry[T: _Entry](entries: list[T], entry_id: str, label: str) -> list[T]:
    """
    Return a copy of the entries without the matching entry.
    """
    _ensure_entry_exists(entries, entry_id, label)
    return [entry for entry in entries if entry.id != entry_id]


def _ensure_entry_exists(entries: list[_Entry], entry_id: str, label: str) -> None:
    """
    Raise if no entry with the given id exists.
    """
    if not any(entry.id == entry_id for entry in entries):
        raise NotFoundError(f"{label} not found.")
