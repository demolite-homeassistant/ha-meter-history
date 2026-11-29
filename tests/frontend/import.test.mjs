import assert from "node:assert/strict";
import { test } from "node:test";

import { formatImportErrors, importSummary, parseImportDate, parseImportText } from "../../custom_components/meter_history/frontend/import.js";

const GOOGLE_DOCS_SAMPLE = `01.11.2020    4156,566
01.12.2020    4224,917
01.01.2021    4325,134
01.02.2021    4434,97
01.06.2021    4618,60`;

test("pasted Google Docs lines with spaces are parsed", () => {
  const { readings, errors } = parseImportText(GOOGLE_DOCS_SAMPLE);
  assert.deepEqual(errors, []);
  assert.deepEqual(readings[0], { date: "2020-11-01", value: 4156.566 });
  assert.deepEqual(readings[4], { date: "2021-06-01", value: 4618.6 });
});

test("tab and semicolon separators and ISO dates work", () => {
  const { readings, errors } = parseImportText("2020-11-01\t4156.566\n2020-12-01 ; 4224,917\r\n");
  assert.deepEqual(errors, []);
  assert.deepEqual(readings.map((r) => r.date), ["2020-11-01", "2020-12-01"]);
});

test("blank lines are ignored but keep line numbers", () => {
  const { readings, errors } = parseImportText("\n01.11.2020 1\n\nfoo 2");
  assert.equal(readings.length, 1);
  assert.deepEqual(errors.map((e) => e.line), [4]);
});

test("every faulty line is reported with its number", () => {
  const { errors } = parseImportText("01.11.2020 1\n31.02.2021 2\n01.03.2021\n01.04.2021 1.234,5\n01.11.2020 3");
  assert.deepEqual(errors.map((e) => e.line), [2, 3, 4, 5]);
  assert.match(errors[0].message, /not a valid date/);
  assert.match(errors[1].message, /date and a value/);
  assert.match(errors[2].message, /must be a number/);
  assert.match(errors[3].message, /already used on line 1/);
});

test("single digit day and month are accepted", () => {
  assert.equal(parseImportDate("1.2.2021"), "2021-02-01");
});

test("summary shows count and date range regardless of order", () => {
  const summary = importSummary([{ date: "2021-01-01" }, { date: "2020-11-01" }]);
  assert.match(summary, /^2 readings found, from .*2020.* to .*2021/);
});

test("errors are joined one per line", () => {
  assert.equal(formatImportErrors([{ line: 2, message: "A" }, { line: 5, message: "B" }]), "Line 2: A\nLine 5: B");
});
