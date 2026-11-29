import { formatPlain, parseDecimal, todayIso } from "./html.js";

export const BASE_FEE_PERIODS = { month: "Month", year: "Year" };

/**
 * Describes each kind of meter entry: its websocket collection, form fields and payload mapping.
 * Field builders receive the entry being edited (or null) and a context with the meter and currency.
 */
export const ENTRY_KINDS = {
  reading: {
    label: "reading",
    collection: "readings",
    idKey: "reading_id",
    dateKey: "date",
    fields: (entry) => [
      dateField("date", "Date", entry?.date),
      decimalField("value", "Meter reading (m³)", entry?.value),
    ],
    payload: (values) => ({
      date: requireDate(values.date),
      value: parseDecimal(values.value, "Meter reading"),
    }),
  },
  swap: {
    label: "meter swap",
    collection: "swaps",
    idKey: "swap_id",
    dateKey: "date",
    fields: (entry) => [
      dateField("date", "Swap date", entry?.date),
      decimalField("old_final", "Final reading of old meter (m³)", entry?.old_final),
      decimalField("new_start", "Start reading of new meter (m³)", entry?.new_start ?? 0),
    ],
    payload: (values) => ({
      date: requireDate(values.date),
      old_final: parseDecimal(values.old_final, "Final reading"),
      new_start: parseDecimal(values.new_start, "Start reading"),
    }),
  },
  gasFactor: {
    label: "gas factor",
    collection: "gas_factors",
    idKey: "factor_id",
    dateKey: "valid_from",
    fields: (entry) => [
      dateField("valid_from", "Valid from", entry?.valid_from),
      decimalField("calorific_value", "Calorific value (kWh/m³)", entry?.calorific_value),
      decimalField("z_number", "Z-number", entry?.z_number),
    ],
    payload: (values) => ({
      valid_from: requireDate(values.valid_from),
      calorific_value: parseDecimal(values.calorific_value, "Calorific value"),
      z_number: parseDecimal(values.z_number, "Z-number"),
    }),
  },
  price: {
    label: "price",
    collection: "prices",
    idKey: "price_id",
    dateKey: "valid_from",
    fields: (entry, { meter, currency }) => [
      { name: "plan_name", label: "Plan name", value: entry?.plan_name ?? "" },
      dateField("valid_from", "Valid from", entry?.valid_from),
      decimalField(
        "unit_price",
        `Price (${priceUnit(meter, currency).label})`,
        entry ? toDisplayPrice(entry.unit_price, meter) : undefined,
      ),
      decimalField("base_fee", `Base fee (${currency})`, entry?.base_fee),
      {
        name: "base_fee_period",
        label: "Base fee per",
        type: "select",
        value: entry?.base_fee_period ?? "month",
        options: Object.entries(BASE_FEE_PERIODS).map(([value, label]) => ({ value, label })),
      },
    ],
    payload: (values, { meter }) => ({
      plan_name: values.plan_name,
      valid_from: requireDate(values.valid_from),
      unit_price: fromDisplayPrice(parseDecimal(values.unit_price, "Price"), meter),
      base_fee: parseDecimal(values.base_fee, "Base fee"),
      base_fee_period: values.base_fee_period,
    }),
  },
};

/**
 * Return how unit prices are shown for a meter: ct per kWh for gas, currency per m³ for water.
 */
export function priceUnit(meter, currency) {
  return meter.meter_type === "gas"
    ? { factor: 100, label: "ct/kWh", decimals: 3 }
    : { factor: 1, label: `${currency}/m³`, decimals: 4 };
}

/**
 * Convert a stored price in currency per unit into the displayed unit.
 */
export function toDisplayPrice(unitPrice, meter) {
  return roundPrice(unitPrice * priceUnit(meter, "").factor);
}

/**
 * Convert a displayed price back into currency per unit for storage.
 */
export function fromDisplayPrice(displayPrice, meter) {
  return roundPrice(displayPrice / priceUnit(meter, "").factor);
}

/**
 * Remove floating point noise from converted prices.
 */
function roundPrice(value) {
  return Number(value.toFixed(8));
}

/**
 * Return the entry of the given kind and id from a meter.
 */
export function findEntry(meter, kind, entryId) {
  return meter[kind.collection].find((entry) => entry.id === entryId) ?? null;
}

/**
 * Return a date field prefilled with the given date or today.
 */
export function dateField(name, label, value) {
  return { name, label, type: "date", value: value ?? todayIso() };
}

/**
 * Return a decimal field that accepts comma and dot.
 */
export function decimalField(name, label, value) {
  return { name, label, inputMode: "decimal", value: value === undefined ? "" : formatPlain(value) };
}

/**
 * Return the date or raise when it is missing.
 */
export function requireDate(value) {
  if (!value) {
    throw new Error("Date is required.");
  }
  return value;
}
