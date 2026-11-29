import assert from "node:assert/strict";
import { test } from "node:test";

import { availableMetrics, buildChartModel, linePath, niceMax, renderYearChart } from "../../custom_components/meter_history/frontend/chart.js";

const months = (...values) => [...values, ...Array(12 - values.length).fill(null)];

const meter = {
  meter_type: "gas",
  monthly: {
    volume: { "2022": months(110, 68), "2021": months(85, 45, 30) },
    energy: { "2021": months(900) },
  },
};

test("metrics follow what the server sent", () => {
  assert.deepEqual(availableMetrics(meter), ["volume", "energy"]);
  assert.deepEqual(availableMetrics({ monthly: { volume: {} } }), ["volume"]);
});

test("years are sorted and keep their colour when new years are added", () => {
  const model = buildChartModel(meter, "volume", { dark: false, currency: "EUR" });
  assert.deepEqual(model.years.map((year) => year.year), [2021, 2022]);

  const withMore = { monthly: { volume: { ...meter.monthly.volume, "2020": months(1) } } };
  const color2021 = (m) => m.years.find((year) => year.year === 2021).color;
  assert.equal(color2021(buildChartModel(withMore, "volume", { dark: false })), color2021(model));
});

test("dark mode uses the dark palette", () => {
  const light = buildChartModel(meter, "volume", { dark: false });
  const dark = buildChartModel(meter, "volume", { dark: true });
  assert.notEqual(light.years[0].color, dark.years[0].color);
});

test("cost uses the currency as unit", () => {
  const model = buildChartModel({ monthly: { cost: { "2024": months(10) } } }, "cost", { dark: false, currency: "EUR" });
  assert.equal(model.unit, "EUR");
});

test("axis maximum is a readable round number above the data", () => {
  assert.equal(niceMax(110), 120);
  assert.equal(niceMax(7.3), 8);
  assert.equal(niceMax(0), 1);
});

test("line breaks at missing months", () => {
  const path = linePath([1, 2, null, 4, ...Array(8).fill(null)], 4);
  assert.equal((path.match(/M/g) ?? []).length, 2);
  assert.equal((path.match(/L/g) ?? []).length, 1);
});

test("card shows legend per year, metric switch and table toggle", () => {
  const model = buildChartModel(meter, "volume", { dark: false });
  const html = renderYearChart(meter, model, false);
  assert.match(html, /2021/);
  assert.match(html, /data-metric="energy"/);
  assert.doesNotMatch(html, /data-metric="cost"/);
  assert.match(html, /Show table/);
  assert.doesNotMatch(html, /<table>/);
});

test("table lists every year with gaps as dashes", () => {
  const model = buildChartModel(meter, "volume", { dark: false });
  const html = renderYearChart(meter, model, true);
  assert.match(html, /<table>/);
  assert.match(html, /Hide table/);
  assert.match(html, /–/);
});

test("meter without comparison data shows a hint", () => {
  const empty = { monthly: { volume: {} } };
  const html = renderYearChart(empty, buildChartModel(empty, "volume", { dark: false }), false);
  assert.match(html, /Not enough readings/);
});

test("hidden years keep their colour but leave lines, table and scale", () => {
  const all = buildChartModel(meter, "volume", { dark: false });
  const model = buildChartModel(meter, "volume", { dark: false, hiddenYears: new Set([2022]) });
  assert.deepEqual(model.visibleYears.map((year) => year.year), [2021]);
  assert.equal(model.years.find((year) => year.year === 2022).color, all.years.find((year) => year.year === 2022).color);
  assert.equal(model.scaleMax, niceMax(85));

  const html = renderYearChart(meter, model, true);
  assert.match(html, /legend-item off" data-action="toggle-year" data-year="2022" aria-pressed="false"/);
  assert.equal((html.match(/class="series"/g) ?? []).length, 1);
  assert.doesNotMatch(html, /<td>2022<\/td>/);
});
