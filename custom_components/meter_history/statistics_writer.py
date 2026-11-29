"""Writes meter statistics to the Home Assistant recorder."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import (
    StatisticData,
    StatisticMeanType,
    StatisticMetaData,
)
from homeassistant.components.recorder.statistics import async_add_external_statistics
from homeassistant.const import UnitOfEnergy, UnitOfVolume
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .core.models import Meter
from .core.statistics_engine import MeterStatistics, StatisticPoint, calculate_statistics


@dataclass(frozen=True, slots=True)
class _Series:
    suffix: str
    unit_class: str | None
    unit: Callable[[HomeAssistant], str]
    points: Callable[[MeterStatistics], list[StatisticPoint]]


_SERIES = (
    _Series("volume", "volume", lambda _: UnitOfVolume.CUBIC_METERS, lambda stats: stats.volume),
    _Series("energy", "energy", lambda _: UnitOfEnergy.KILO_WATT_HOUR, lambda stats: stats.energy),
    _Series("cost", None, lambda hass: hass.config.currency, lambda stats: stats.cost),
)


def statistic_id(meter_id: str, suffix: str) -> str:
    """
    Return the external statistic id for one series of a meter.
    """
    return f"{DOMAIN}:{meter_id}_{suffix}"


class StatisticsWriter:
    def __init__(self, hass: HomeAssistant) -> None:
        self._hass = hass
        self._known_meter_ids: set[str] = set()

    @callback
    def async_sync(self, meters: list[Meter]) -> None:
        """
        Rebuild the statistics of all meters and clear those of removed meters.
        """
        current_ids = {meter.id for meter in meters}
        for meter_id in self._known_meter_ids - current_ids:
            self._clear(meter_id)
        for meter in meters:
            self._rebuild(meter)
        self._known_meter_ids = current_ids

    def _rebuild(self, meter: Meter) -> None:
        """
        Clear the statistics of a meter and write them again in full.
        """
        self._clear(meter.id)
        statistics = calculate_statistics(meter)
        for series in _SERIES:
            points = series.points(statistics)
            if points:
                async_add_external_statistics(
                    self._hass, self._metadata(meter, series), [_to_data(point) for point in points]
                )

    def _clear(self, meter_id: str) -> None:
        """
        Queue the removal of all statistics of a meter.
        """
        ids = [statistic_id(meter_id, series.suffix) for series in _SERIES]
        get_instance(self._hass).async_clear_statistics(ids)

    def _metadata(self, meter: Meter, series: _Series) -> StatisticMetaData:
        """
        Return the recorder metadata for one series of a meter.
        """
        return StatisticMetaData(
            mean_type=StatisticMeanType.NONE,
            has_sum=True,
            name=f"{meter.name} {series.suffix}",
            source=DOMAIN,
            statistic_id=statistic_id(meter.id, series.suffix),
            unit_class=series.unit_class,
            unit_of_measurement=series.unit(self._hass),
        )


def _to_data(point: StatisticPoint) -> StatisticData:
    """
    Convert a calculated point into recorder data booked at local midnight.
    """
    return StatisticData(
        start=dt_util.start_of_local_day(point.day),
        state=point.state,
        sum=point.sum,
    )
