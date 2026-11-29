"""Runtime data shared by the Meter History integration."""

from __future__ import annotations

from dataclasses import dataclass

from .core.meter_service import MeterService
from .core.tariff_service import TariffService


@dataclass(slots=True, frozen=True)
class MeterHistoryRuntime:
    meters: MeterService
    tariffs: TariffService
