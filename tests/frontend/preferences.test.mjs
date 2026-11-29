import assert from "node:assert/strict";
import { test } from "node:test";

import { loadHiddenYears, saveHiddenYears } from "../../custom_components/meter_history/frontend/preferences.js";

test("hidden years are remembered per meter", () => {
  const store = new Map();
  globalThis.localStorage = { getItem: (key) => store.get(key) ?? null, setItem: (key, value) => store.set(key, value) };
  saveHiddenYears("a", new Set([2020]));
  assert.deepEqual([...loadHiddenYears("a")], [2020]);
  assert.deepEqual([...loadHiddenYears("b")], []);
});

test("unavailable storage falls back to showing all years", () => {
  globalThis.localStorage = { getItem: () => { throw new Error("blocked"); }, setItem: () => { throw new Error("blocked"); } };
  assert.doesNotThrow(() => saveHiddenYears("a", new Set([2020])));
  assert.deepEqual([...loadHiddenYears("a")], []);
});
