import assert from "node:assert/strict";
import { test } from "node:test";

import { ENTRY_KINDS, findEntry } from "../../custom_components/meter_history/frontend/entries.js";
import { parseDecimal } from "../../custom_components/meter_history/frontend/html.js";
import { renderTabs, timelineEntries } from "../../custom_components/meter_history/frontend/tabs.js";

const renderEntries = (meter) => renderTabs(meter, "readings", "EUR");

const meter = {
  id: "m",
  meter_type: "gas",
  costs_enabled: true,
  gas_factors: [],
  prices: [],
  readings: [
    { id: "r1", date: "2026-01-01", value: 1000 },
    { id: "r2", date: "2026-03-01", value: 40 },
  ],
  swaps: [{ id: "s1", date: "2026-02-01", old_final: 1050, new_start: 0 }],
};

test("comma and dot are both accepted as decimal separator", () => {
  assert.equal(parseDecimal("12,345", "Value"), 12.345);
  assert.equal(parseDecimal(" 12.5 ", "Value"), 12.5);
  assert.equal(parseDecimal("7", "Value"), 7);
});

test("invalid numbers are rejected with the field label", () => {
  for (const text of ["", "abc", "1.234,5", "-1", "1,2,3"]) {
    assert.throws(() => parseDecimal(text, "Value"), /Value must be a number/);
  }
});

test("timeline mixes readings and swaps newest first", () => {
  assert.deepEqual(
    timelineEntries(meter).map((entry) => entry.id),
    ["r2", "s1", "r1"],
  );
});

test("swaps are marked in the table and show old and new value", () => {
  const html = renderEntries(meter);
  assert.match(html, /Meter swap/);
  assert.match(html, /→/);
  assert.match(html, /data-kind="swap" data-id="s1"/);
});

test("meter without entries shows add buttons and empty hint", () => {
  const html = renderEntries({ ...meter, readings: [], swaps: [] });
  assert.match(html, /No readings yet/);
  assert.match(html, /data-kind="reading"/);
  assert.match(html, /data-kind="swap"/);
});

test("reading payload parses the value and keeps the date", () => {
  const payload = ENTRY_KINDS.reading.payload({ date: "2026-04-01", value: "45,5" });
  assert.deepEqual(payload, { date: "2026-04-01", value: 45.5 });
});

test("missing date is rejected before sending", () => {
  assert.throws(() => ENTRY_KINDS.reading.payload({ date: "", value: "1" }), /Date is required/);
});

test("swap form starts the new meter at zero", () => {
  const newStart = ENTRY_KINDS.swap.fields(null).find((field) => field.name === "new_start");
  assert.equal(newStart.value, "0");
});

test("edit form is prefilled from the existing entry", () => {
  const fields = ENTRY_KINDS.swap.fields(findEntry(meter, ENTRY_KINDS.swap, "s1"));
  const values = Object.fromEntries(fields.map((field) => [field.name, field.value]));
  assert.equal(values.date, "2026-02-01");
  assert.equal(parseDecimal(values.old_final, "x"), 1050);
});
