"""Data models for meters, readings and meter swaps."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Any
from uuid import uuid4


class MeterType(StrEnum):
    GAS = "gas"
    WATER = "water"


class BaseFeePeriod(StrEnum):
    MONTH = "month"
    YEAR = "year"


_MONTHS_PER_PERIOD = {BaseFeePeriod.MONTH: 1, BaseFeePeriod.YEAR: 12}


@dataclass(frozen=True, slots=True)
class BaseFee:
    amount: float
    period: BaseFeePeriod = BaseFeePeriod.MONTH

    def monthly_amount(self) -> float:
        """
        Return the share of the base fee booked on each first of a month.
        """
        return self.amount / _MONTHS_PER_PERIOD[self.period]


@dataclass(slots=True)
class Reading:
    id: str
    date: date
    value: float

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the reading for storage and the websocket API.
        """
        return {"id": self.id, "date": self.date.isoformat(), "value": self.value}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Reading:
        """
        Create a reading from its serialised form.
        """
        return cls(data["id"], date.fromisoformat(data["date"]), float(data["value"]))


@dataclass(slots=True)
class MeterSwap:
    id: str
    date: date
    old_final: float
    new_start: float

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the meter swap for storage and the websocket API.
        """
        return {
            "id": self.id,
            "date": self.date.isoformat(),
            "old_final": self.old_final,
            "new_start": self.new_start,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MeterSwap:
        """
        Create a meter swap from its serialised form.
        """
        return cls(
            data["id"],
            date.fromisoformat(data["date"]),
            float(data["old_final"]),
            float(data["new_start"]),
        )


@dataclass(slots=True)
class GasFactor:
    id: str
    valid_from: date
    calorific_value: float
    z_number: float

    @classmethod
    def create(cls, valid_from: date, calorific_value: float, z_number: float) -> GasFactor:
        """
        Create a gas factor with a new id.
        """
        return cls(new_id(), valid_from, calorific_value, z_number)

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the gas factor for storage and the websocket API.
        """
        return {
            "id": self.id,
            "valid_from": self.valid_from.isoformat(),
            "calorific_value": self.calorific_value,
            "z_number": self.z_number,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GasFactor:
        """
        Create a gas factor from its serialised form.
        """
        return cls(
            data["id"],
            date.fromisoformat(data["valid_from"]),
            float(data["calorific_value"]),
            float(data["z_number"]),
        )


@dataclass(slots=True)
class PriceEntry:
    id: str
    plan_name: str
    valid_from: date
    unit_price: float
    base_fee: BaseFee

    @classmethod
    def create(cls, plan_name: str, valid_from: date, unit_price: float, base_fee: BaseFee) -> PriceEntry:
        """
        Create a price entry with a new id.
        """
        return cls(new_id(), plan_name, valid_from, unit_price, base_fee)

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the price entry for storage and the websocket API.
        """
        return {
            "id": self.id,
            "plan_name": self.plan_name,
            "valid_from": self.valid_from.isoformat(),
            "unit_price": self.unit_price,
            "base_fee": self.base_fee.amount,
            "base_fee_period": self.base_fee.period.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PriceEntry:
        """
        Create a price entry from its serialised form.
        """
        return cls(
            data["id"],
            data["plan_name"],
            date.fromisoformat(data["valid_from"]),
            float(data["unit_price"]),
            BaseFee(
                float(data["base_fee"]),
                BaseFeePeriod(data.get("base_fee_period", BaseFeePeriod.MONTH)),
            ),
        )


@dataclass(slots=True)
class Meter:
    id: str
    name: str
    meter_type: MeterType
    meter_number: str | None = None
    costs_enabled: bool = False
    readings: list[Reading] = field(default_factory=list)
    swaps: list[MeterSwap] = field(default_factory=list)
    gas_factors: list[GasFactor] = field(default_factory=list)
    prices: list[PriceEntry] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """
        Serialise the meter including all of its entries.
        """
        return {
            "id": self.id,
            "name": self.name,
            "meter_type": self.meter_type.value,
            "meter_number": self.meter_number,
            "costs_enabled": self.costs_enabled,
            "readings": [reading.to_dict() for reading in self.readings],
            "swaps": [swap.to_dict() for swap in self.swaps],
            "gas_factors": [factor.to_dict() for factor in self.gas_factors],
            "prices": [price.to_dict() for price in self.prices],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Meter:
        """
        Create a meter from its serialised form.
        """
        return cls(
            id=data["id"],
            name=data["name"],
            meter_type=MeterType(data["meter_type"]),
            meter_number=data.get("meter_number"),
            costs_enabled=bool(data.get("costs_enabled", False)),
            readings=[Reading.from_dict(item) for item in data.get("readings", [])],
            swaps=[MeterSwap.from_dict(item) for item in data.get("swaps", [])],
            gas_factors=[GasFactor.from_dict(item) for item in data.get("gas_factors", [])],
            prices=[PriceEntry.from_dict(item) for item in data.get("prices", [])],
        )


def new_id() -> str:
    """
    Return a new unique identifier.
    """
    return uuid4().hex
