import { priceUnit, toDisplayPrice } from "./entries.js";
import { escapeHtml, formatNumber } from "./html.js";
import { METRICS, metricUnit } from "./metrics.js";

const PERCENT_DECIMALS = 1;
const MONTHS_PER_YEAR = 12;

/**
 * Render the key figure tiles of one metric for the details card.
 * The forecast year is the current calendar year.
 */
export function renderKeyFigures(meter, metric, { currency, year }) {
  const lastMonth = meter.key_figures?.last_month;
  const figures = meter.key_figures?.metrics?.[metric];
  if (!lastMonth || !figures) {
    return `<div class="key-figures"><span class="muted">Not enough readings for key figures yet</span></div>`;
  }
  const format = (value) => formatMetricValue(value, metric, currency);
  const tiles = [
    renderTile(formatMonth(lastMonth), format(figures.vs_previous_month.value), [
      renderChange(figures.vs_previous_month, formatMonth(shiftMonth(lastMonth, -1))),
      renderChange(figures.vs_last_year, formatMonth(shiftMonth(lastMonth, -MONTHS_PER_YEAR))),
    ]),
    renderTile("Last 12 months", format(figures.rolling_year.value), [
      renderChange(figures.rolling_year, "12 months before"),
    ]),
    renderTile(`Forecast ${year}`, format(figures.forecast.value), [renderChange(figures.forecast, String(year - 1))]),
    ...(metric === "cost" ? renderCostSplit(figures.cost_split, meter, currency) : []),
  ];
  return `<div class="key-figures">${tiles.join("")}</div>`;
}

/**
 * Format a percent change with sign, or a dash when there is none.
 */
export function formatChange(changePercent) {
  if (changePercent === null || changePercent === undefined) {
    return "–";
  }
  const sign = changePercent > 0 ? "+" : "";
  return `${sign}${formatNumber(changePercent, PERCENT_DECIMALS)} %`;
}

/**
 * Return the month text the given number of months later, or earlier for negative offsets.
 */
export function shiftMonth(monthText, offset) {
  const [year, month] = monthText.split("-").map(Number);
  const index = year * MONTHS_PER_YEAR + month - 1 + offset;
  const shiftedMonth = (index % MONTHS_PER_YEAR) + 1;
  return `${Math.floor(index / MONTHS_PER_YEAR)}-${String(shiftedMonth).padStart(2, "0")}`;
}

/**
 * Render the base fee, usage cost and effective price tiles of the last month.
 */
function renderCostSplit(split, meter, currency) {
  const money = (value) => formatMetricValue(value, "cost", currency);
  const unit = priceUnit(meter, currency);
  const price = split?.effective_price ?? null;
  const priceText =
    price === null ? "–" : `${formatNumber(toDisplayPrice(price, meter), unit.decimals)} ${escapeHtml(unit.label)}`;
  return [
    renderTile("Base fee", money(split?.base_fee ?? null)),
    renderTile("Usage cost", money(split?.usage ?? null)),
    renderTile("Effective price", priceText),
  ];
}

/**
 * Render one tile with a label, a value and optional change lines.
 */
function renderTile(label, valueText, changes = []) {
  return `
    <div class="figure">
      <div class="figure-label">${escapeHtml(label)}</div>
      <div class="figure-value">${valueText}</div>
      ${changes.join("")}
    </div>`;
}

/**
 * Render the percent change against a named comparison period.
 */
function renderChange(comparison, againstLabel) {
  return `<div class="figure-change">${formatChange(comparison.change_percent)} vs ${escapeHtml(againstLabel)}</div>`;
}

/**
 * Format a metric value with its unit, or a dash when there is no value.
 */
function formatMetricValue(value, metric, currency) {
  if (value === null || value === undefined) {
    return "–";
  }
  return `${formatNumber(value, METRICS[metric].decimals)} ${escapeHtml(metricUnit(metric, currency))}`;
}

/**
 * Format a month text as short month name and year in the user's locale.
 */
function formatMonth(monthText) {
  const [year, month] = monthText.split("-").map(Number);
  return new Date(year, month - 1, 1).toLocaleDateString(undefined, { month: "short", year: "numeric" });
}
