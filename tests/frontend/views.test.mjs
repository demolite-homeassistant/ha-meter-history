import assert from "node:assert/strict";
import { test } from "node:test";

import { escapeHtml } from "../../custom_components/meter_history/frontend/html.js";
import { meterFields, renderMeterDetail, renderMeterList } from "../../custom_components/meter_history/frontend/views.js";

const meter = {
  id: "abc",
  name: "Gas <b>",
  meter_type: "gas",
  meter_number: "G-1",
  costs_enabled: true,
  latest: { date: "2026-03-01", value: 40 },
};

test("escapeHtml neutralises markup characters", () => {
  assert.equal(escapeHtml(`<a href="x">&'</a>`), "&lt;a href=&quot;x&quot;&gt;&amp;&#39;&lt;/a&gt;");
});

test("empty meter list shows the empty hint and add button", () => {
  const html = renderMeterList([]);
  assert.match(html, /No meters yet/);
  assert.match(html, /data-action="add-meter"/);
});

test("meter card escapes the name and links to the meter", () => {
  const html = renderMeterList([meter]);
  assert.match(html, /Gas &lt;b&gt;/);
  assert.doesNotMatch(html, /Gas <b>/);
  assert.match(html, /data-id="abc"/);
});

test("meter without entries shows no readings hint", () => {
  assert.match(renderMeterList([{ ...meter, latest: null }]), /No readings yet/);
});

test("detail page offers edit and delete", () => {
  const html = renderMeterDetail(meter);
  assert.match(html, /data-action="edit-meter"/);
  assert.match(html, /data-action="delete-meter"/);
});

test("type can only be chosen when creating a meter", () => {
  assert.ok(meterFields(null).some((field) => field.name === "meter_type"));
  assert.ok(!meterFields(meter).some((field) => field.name === "meter_type"));
});

test("edit form is prefilled with the meter values", () => {
  const values = Object.fromEntries(meterFields(meter).map((field) => [field.name, field.value]));
  assert.deepEqual(values, { name: "Gas <b>", meter_number: "G-1", costs_enabled: true });
});

test("latest date is shown without brackets", () => {
  const html = renderMeterList([meter]) + renderMeterDetail(meter);
  assert.match(html, /class="date"/);
  assert.doesNotMatch(html, /\(\d/);
});

test("meter without entries shows no date", () => {
  assert.doesNotMatch(renderMeterList([{ ...meter, latest: null }]), /class="date"/);
});
