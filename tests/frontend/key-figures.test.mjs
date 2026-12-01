import assert from "node:assert/strict";
import { test } from "node:test";

import {
  formatChange,
  renderKeyFigures,
  shiftMonth,
} from "../../custom_components/meter_history/frontend/key-figures.js";
import { renderMeterDetail } from "../../custom_components/meter_history/frontend/views.js";

const comparison = (value, change_percent) => ({ value, change_percent });

const figures = (overrides = {}) => ({
  vs_previous_month: comparison(12, 20),
  vs_last_year: comparison(12, -25),
  rolling_year: comparison(140, null),
  forecast: comparison(null, null),
  cost_split: null,
  ...overrides,
});

const meter = {
  id: "m",
  name: "Gas",
  meter_type: "gas",
  costs_enabled: true,
  key_figures: {
    last_month: "2026-10",
    metrics: {
      volume: figures(),
      cost: figures({ cost_split: { base_fee: 10, usage: 25.5, effective_price: 0.12345 } }),
    },
  },
};

const options = { currency: "EUR", year: 2026 };

test("changes carry a sign and neutral dash when missing", () => {
  assert.equal(formatChange(20), "+20.0 %");
  assert.equal(formatChange(-25), "-25.0 %");
  assert.equal(formatChange(0), "0.0 %");
  assert.equal(formatChange(null), "–");
});

test("months shift across year boundaries", () => {
  assert.equal(shiftMonth("2026-01", -1), "2025-12");
  assert.equal(shiftMonth("2026-10", -12), "2025-10");
  assert.equal(shiftMonth("2025-12", 1), "2026-01");
});

test("last month tile compares with previous month and last year", () => {
  const html = renderKeyFigures(meter, "volume", options);
  assert.match(html, /12\.0 m³/);
  assert.match(html, /\+20\.0 % vs/);
  assert.match(html, /-25\.0 % vs/);
});

test("missing values and percentages show a dash", () => {
  const html = renderKeyFigures(meter, "volume", options);
  assert.match(html, /– vs 12 months before/);
  assert.match(html, /Forecast 2026<\/div>\s*<div class="figure-value">–<\/div>/);
  assert.match(html, /vs 2025/);
});

test("cost split only shows for cost with gas price in ct per kWh", () => {
  assert.doesNotMatch(renderKeyFigures(meter, "volume", options), /Base fee/);
  const html = renderKeyFigures(meter, "cost", options);
  assert.match(html, /Base fee<\/div>\s*<div class="figure-value">10\.00 EUR/);
  assert.match(html, /Usage cost<\/div>\s*<div class="figure-value">25\.50 EUR/);
  assert.match(html, /12\.345 ct\/kWh/);
});

test("cost split without data shows dashes", () => {
  const empty = { ...meter, key_figures: { ...meter.key_figures, metrics: { cost: figures() } } };
  const html = renderKeyFigures(empty, "cost", options);
  assert.match(html, /Base fee<\/div>\s*<div class="figure-value">–/);
  assert.match(html, /Effective price<\/div>\s*<div class="figure-value">–/);
});

test("meter without key figures shows a hint", () => {
  const html = renderKeyFigures({ ...meter, key_figures: { last_month: null, metrics: {} } }, "volume", options);
  assert.match(html, /Not enough readings for key figures yet/);
});

test("details card contains the key figures", () => {
  const html = renderMeterDetail(meter, renderKeyFigures(meter, "volume", options));
  assert.match(html, /class="detail-body"/);
  assert.match(html, /class="key-figures"/);
});
