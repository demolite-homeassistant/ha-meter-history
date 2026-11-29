import assert from "node:assert/strict";
import { test } from "node:test";

import { ENTRY_KINDS } from "../../custom_components/meter_history/frontend/entries.js";
import { availableTabs, coverageWarning, renderTabs } from "../../custom_components/meter_history/frontend/tabs.js";

const readings = [
  { id: "r1", date: "2020-01-01", value: 0 },
  { id: "r2", date: "2024-06-01", value: 100 },
  { id: "r3", date: "2025-06-01", value: 200 },
];

function gasMeter(overrides = {}) {
  return { id: "m", meter_type: "gas", costs_enabled: true, readings, swaps: [], gas_factors: [], prices: [], ...overrides };
}

test("water meters have no gas factor tab", () => {
  assert.deepEqual(availableTabs(gasMeter()), ["readings", "factors", "prices"]);
  assert.deepEqual(availableTabs(gasMeter({ meter_type: "water" })), ["readings", "prices"]);
});

test("active tab is highlighted", () => {
  assert.match(renderTabs(gasMeter(), "prices", "EUR"), /class="tab active" data-action="select-tab" data-tab="prices"/);
});

test("warning names the first valid date when older readings exist", () => {
  const factors = [{ id: "f", valid_from: "2025-01-01", calorific_value: 11, z_number: 0.95 }];
  assert.match(coverageWarning(gasMeter(), factors, "kWh values"), /Readings before .* have no kWh values/);
});

test("no warning when every booked reading is covered", () => {
  const factors = [{ id: "f", valid_from: "2024-01-01", calorific_value: 11, z_number: 0.95 }];
  assert.equal(coverageWarning(gasMeter(), factors, "kWh values"), null);
});

test("first reading is only a baseline and needs no coverage", () => {
  const meter = gasMeter({ readings: [readings[0], { id: "x", date: "2025-02-01", value: 5 }] });
  const factors = [{ id: "f", valid_from: "2025-01-01", calorific_value: 11, z_number: 0.95 }];
  assert.equal(coverageWarning(meter, factors, "kWh values"), null);
});

test("warning when no entries exist at all", () => {
  assert.equal(coverageWarning(gasMeter(), [], "costs"), "Readings have no costs yet.");
});

test("no warning for a meter with a single reading", () => {
  assert.equal(coverageWarning(gasMeter({ readings: [readings[0]] }), [], "costs"), null);
});

test("prices tab shows a hint when costs are off", () => {
  assert.match(renderTabs(gasMeter({ costs_enabled: false }), "prices", "EUR"), /Costs are off/);
  assert.doesNotMatch(renderTabs(gasMeter(), "prices", "EUR"), /Costs are off/);
});

test("prices are listed newest first with currency and escaped plan name", () => {
  const prices = [
    { id: "p1", plan_name: "Old", valid_from: "2024-01-01", unit_price: 0.1, base_fee: 10 },
    { id: "p2", plan_name: "<New>", valid_from: "2025-01-01", unit_price: 0.12, base_fee: 12.5 },
  ];
  const html = renderTabs(gasMeter({ prices }), "prices", "EUR");
  assert.ok(html.indexOf("&lt;New&gt;") < html.indexOf("Old"));
  assert.match(html, /12,000 ct\/kWh|12\.000 ct\/kWh|12 ct\/kWh|12[.,]00 ct\/kWh/);
});

test("water prices are per cubic metre", () => {
  const prices = [{ id: "p", plan_name: "Water", valid_from: "2020-01-01", unit_price: 2, base_fee: 0 }];
  assert.match(renderTabs(gasMeter({ meter_type: "water", prices }), "prices", "EUR"), /EUR\/m³/);
  const fields = ENTRY_KINDS.price.fields(null, { meter: { meter_type: "water" }, currency: "EUR" });
  assert.equal(fields.find((field) => field.name === "unit_price").label, "Price (EUR/m³)");
});

test("gas factor and price payloads are parsed", () => {
  assert.deepEqual(
    ENTRY_KINDS.gasFactor.payload({ valid_from: "2025-01-01", calorific_value: "11,2", z_number: "0.95" }),
    { valid_from: "2025-01-01", calorific_value: 11.2, z_number: 0.95 },
  );
  assert.deepEqual(
    ENTRY_KINDS.price.payload(
      { plan_name: "Basic", valid_from: "2025-01-01", unit_price: "10,895", base_fee: "12,50" },
      { meter: { meter_type: "gas" } },
    ),
    { plan_name: "Basic", valid_from: "2025-01-01", unit_price: 0.10895, base_fee: 12.5, base_fee_period: undefined },
  );
});

test("price form offers month and year with month as default", () => {
  const field = ENTRY_KINDS.price.fields(null, { meter: { meter_type: "gas" }, currency: "EUR" })
    .find((f) => f.name === "base_fee_period");
  assert.equal(field.value, "month");
  assert.deepEqual(field.options.map((o) => o.value), ["month", "year"]);
  const payload = ENTRY_KINDS.price.payload(
    { plan_name: "A", valid_from: "2025-01-01", unit_price: "0", base_fee: "150", base_fee_period: "year" },
    { meter: { meter_type: "gas" } },
  );
  assert.equal(payload.base_fee_period, "year");
});

test("price table shows the base fee period", () => {
  const prices = [
    { id: "p1", plan_name: "A", valid_from: "2024-01-01", unit_price: 0.1, base_fee: 10, base_fee_period: "month" },
    { id: "p2", plan_name: "B", valid_from: "2025-01-01", unit_price: 0.1, base_fee: 150, base_fee_period: "year" },
  ];
  const html = renderTabs(gasMeter({ prices }), "prices", "EUR");
  assert.match(html, /EUR \/ month/);
  assert.match(html, /EUR \/ year/);
});

test("gas prices are entered in ct per kWh and stored in currency", () => {
  const meter = { meter_type: "gas" };
  const fields = ENTRY_KINDS.price.fields(
    { plan_name: "A", valid_from: "2025-01-01", unit_price: 0.10895, base_fee: 10, base_fee_period: "month" },
    { meter, currency: "EUR" },
  );
  const price = fields.find((field) => field.name === "unit_price");
  assert.equal(price.label, "Price (ct/kWh)");
  assert.equal(Number(price.value.replace(",", ".")), 10.895);
});

test("water prices stay in currency per cubic metre", () => {
  const payload = ENTRY_KINDS.price.payload(
    { plan_name: "W", valid_from: "2025-01-01", unit_price: "2,153", base_fee: "0" },
    { meter: { meter_type: "water" } },
  );
  assert.equal(payload.unit_price, 2.153);
});
