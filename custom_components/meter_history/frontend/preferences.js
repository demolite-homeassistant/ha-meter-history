const HIDDEN_YEARS_KEY = "meter_history.hidden_years";

/**
 * Return the hidden chart years of a meter remembered in this browser.
 */
export function loadHiddenYears(meterId) {
  return new Set(readAll()[meterId] ?? []);
}

/**
 * Remember the hidden chart years of a meter in this browser.
 */
export function saveHiddenYears(meterId, hiddenYears) {
  const all = readAll();
  all[meterId] = [...hiddenYears];
  try {
    localStorage.setItem(HIDDEN_YEARS_KEY, JSON.stringify(all));
  } catch {
    // Storage can be unavailable; the selection then lasts until the page reloads.
  }
}

/**
 * Read all remembered selections, or nothing when storage is unavailable or broken.
 */
function readAll() {
  try {
    return JSON.parse(localStorage.getItem(HIDDEN_YEARS_KEY) ?? "{}") ?? {};
  } catch {
    return {};
  }
}
