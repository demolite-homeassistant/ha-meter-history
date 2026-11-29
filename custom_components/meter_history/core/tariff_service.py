"""Use cases for managing gas factors and prices of a meter."""

from __future__ import annotations

from dataclasses import replace

from .errors import ValidationError
from .models import GasFactor, Meter, MeterType, PriceEntry
from .service_base import MeterServiceBase, remove_entry, replace_entry
from .validation import (
    BASE_FEE_DECIMALS,
    FACTOR_DECIMALS,
    UNIT_PRICE_DECIMALS,
    ensure_unique_dates,
    normalize_name,
    validate_positive,
    validate_value,
)


class TariffService(MeterServiceBase):
    async def async_add_gas_factor(self, meter_id: str, factor: GasFactor) -> GasFactor:
        """
        Add a validated gas factor to a gas meter.
        """
        meter = self._get_gas_meter(meter_id)
        _validate_gas_factor(factor)
        await self._async_apply_gas_factors(meter, [*meter.gas_factors, factor])
        return factor

    async def async_update_gas_factor(self, meter_id: str, factor: GasFactor) -> GasFactor:
        """
        Replace an existing gas factor of a gas meter.
        """
        meter = self._get_gas_meter(meter_id)
        _validate_gas_factor(factor)
        factors = replace_entry(meter.gas_factors, factor, "Gas factor")
        await self._async_apply_gas_factors(meter, factors)
        return factor

    async def async_delete_gas_factor(self, meter_id: str, factor_id: str) -> None:
        """
        Remove a gas factor from a gas meter.
        """
        meter = self._get_gas_meter(meter_id)
        factors = remove_entry(meter.gas_factors, factor_id, "Gas factor")
        await self._async_apply_gas_factors(meter, factors)

    async def async_add_price(self, meter_id: str, price: PriceEntry) -> PriceEntry:
        """
        Add a validated price entry to a meter.
        """
        meter = self.get_meter(meter_id)
        price = _normalize_price(price)
        await self._async_apply_prices(meter, [*meter.prices, price])
        return price

    async def async_update_price(self, meter_id: str, price: PriceEntry) -> PriceEntry:
        """
        Replace an existing price entry of a meter.
        """
        meter = self.get_meter(meter_id)
        price = _normalize_price(price)
        prices = replace_entry(meter.prices, price, "Price")
        await self._async_apply_prices(meter, prices)
        return price

    async def async_delete_price(self, meter_id: str, price_id: str) -> None:
        """
        Remove a price entry from a meter.
        """
        meter = self.get_meter(meter_id)
        prices = remove_entry(meter.prices, price_id, "Price")
        await self._async_apply_prices(meter, prices)

    def _get_gas_meter(self, meter_id: str) -> Meter:
        """
        Return the meter or raise if it is not a gas meter.
        """
        meter = self.get_meter(meter_id)
        if meter.meter_type is not MeterType.GAS:
            raise ValidationError("Gas factors are only available for gas meters.")
        return meter

    async def _async_apply_gas_factors(self, meter: Meter, factors: list[GasFactor]) -> None:
        """
        Store the gas factors sorted by date after checking for duplicate dates.
        """
        meter.gas_factors = _sorted_by_valid_from(factors)
        await self._repository.async_save()

    async def _async_apply_prices(self, meter: Meter, prices: list[PriceEntry]) -> None:
        """
        Store the price entries sorted by date after checking for duplicate dates.
        """
        meter.prices = _sorted_by_valid_from(prices)
        await self._repository.async_save()


def _validate_gas_factor(factor: GasFactor) -> None:
    """
    Validate both values of a gas factor.
    """
    validate_positive("Calorific value", factor.calorific_value, FACTOR_DECIMALS)
    validate_positive("Z-number", factor.z_number, FACTOR_DECIMALS)


def _normalize_price(price: PriceEntry) -> PriceEntry:
    """
    Validate the price entry and return it with a trimmed plan name.
    """
    validate_value("Price", price.unit_price, UNIT_PRICE_DECIMALS)
    validate_value("Base fee", price.base_fee.amount, BASE_FEE_DECIMALS)
    return replace(price, plan_name=normalize_name(price.plan_name, "Plan name"))


def _sorted_by_valid_from[T: (GasFactor, PriceEntry)](entries: list[T]) -> list[T]:
    """
    Return the entries sorted by valid from date, raising if a date repeats.
    """
    ensure_unique_dates(entries, lambda entry: entry.valid_from)
    return sorted(entries, key=lambda entry: entry.valid_from)
