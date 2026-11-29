const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

/**
 * Escape a value for safe use inside HTML text and attributes.
 */
export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ESCAPES[char]);
}

/**
 * Format a number in the user's locale with at least the given decimals and at most maxDecimals.
 */
export function formatNumber(value, decimals, maxDecimals = decimals) {
  return Number(value).toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: maxDecimals,
  });
}

/**
 * Format an ISO date string in the user's locale.
 */
export function formatDate(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString();
}

/**
 * Parse a non-negative decimal number that uses a comma or a dot as separator.
 */
export function parseDecimal(text, label) {
  const trimmed = String(text ?? "").trim();
  if (!/^\d+([.,]\d+)?$/.test(trimmed)) {
    throw new Error(`${label} must be a number.`);
  }
  return Number(trimmed.replace(",", "."));
}

/**
 * Format a number for an input field in the user's locale, without grouping.
 */
export function formatPlain(value) {
  return Number(value).toLocaleString(undefined, { useGrouping: false, maximumFractionDigits: 4 });
}

/**
 * Return today's local date as an ISO date string.
 */
export function todayIso() {
  const now = new Date();
  const pad = (part) => String(part).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}
