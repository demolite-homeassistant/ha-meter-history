import { priceUnit, toDisplayPrice } from "./entries.js";
import { escapeHtml, formatDate, formatNumber } from "./html.js";

const READING_DECIMALS = 3;
const FACTOR_DECIMALS = 4;
const MIN_PRICE_DECIMALS = 2;
const FEE_DECIMALS = 2;

export const TABS = {
  readings: { label: "Readings", render: renderReadingsTab },
  factors: { label: "Gas factors", render: renderFactorsTab, gasOnly: true },
  prices: { label: "Prices", render: renderPricesTab },
};

/**
 * Return the tab keys available for a meter. Gas factors only exist for gas meters.
 */
export function availableTabs(meter) {
  return Object.keys(TABS).filter((key) => !TABS[key].gasOnly || meter.meter_type === "gas");
}

/**
 * Render the tab bar and the content of the active tab.
 */
export function renderTabs(meter, activeTab, currency) {
  const bar = availableTabs(meter)
    .map((key) => {
      const active = key === activeTab ? "active" : "";
      return `<button class="tab ${active}" data-action="select-tab" data-tab="${key}">${TABS[key].label}</button>`;
    })
    .join("");
  return `
    <div class="card narrow">
      <div class="tabs">${bar}</div>
      ${TABS[activeTab].render(meter, currency)}
    </div>`;
}

/**
 * Return readings and swaps of a meter as one list, newest first.
 */
export function timelineEntries(meter) {
  const readings = meter.readings.map((entry) => ({ ...entry, kind: "reading" }));
  const swaps = meter.swaps.map((entry) => ({ ...entry, kind: "swap" }));
  return [...readings, ...swaps].sort((a, b) => b.date.localeCompare(a.date));
}

/**
 * Return a warning when consumption is booked before the first valid entry, or null when all is covered.
 */
export function coverageWarning(meter, validEntries, missingWhat) {
  const bookingDates = timelineEntries(meter).map((entry) => entry.date).sort().slice(1);
  if (bookingDates.length === 0) {
    return null;
  }
  if (validEntries.length === 0) {
    return `Readings have no ${missingWhat} yet.`;
  }
  const firstValid = validEntries.map((entry) => entry.valid_from).sort()[0];
  return bookingDates.some((day) => day < firstValid)
    ? `Readings before ${formatDate(firstValid)} have no ${missingWhat}.`
    : null;
}

/**
 * Render the readings tab with readings and swaps in one table.
 */
function renderReadingsTab(meter) {
  return renderEntryTable({
    buttons: [
      { action: "import-readings", label: "Import" },
      { kind: "swap", label: "Add meter swap" },
      { kind: "reading", label: "Add reading", primary: true },
    ],
    headers: ["Date", "Type", { label: "Value", numeric: true }],
    rows: timelineEntries(meter).map((entry) => ({
      kind: entry.kind,
      id: entry.id,
      cells: [formatDate(entry.date), renderEntryType(entry), { html: renderEntryValue(entry), numeric: true }],
    })),
    emptyText: "No readings yet",
  });
}

/**
 * Render the gas factors tab.
 */
function renderFactorsTab(meter) {
  return renderEntryTable({
    notices: [warning(coverageWarning(meter, meter.gas_factors, "kWh values"))],
    buttons: [{ kind: "gasFactor", label: "Add gas factor", primary: true }],
    headers: ["Valid from", { label: "Calorific value", numeric: true }, { label: "Z-number", numeric: true }],
    rows: newestFirst(meter.gas_factors).map((factor) => ({
      kind: "gasFactor",
      id: factor.id,
      cells: [
        formatDate(factor.valid_from),
        { html: `${formatNumber(factor.calorific_value, FACTOR_DECIMALS)} kWh/m³`, numeric: true },
        { html: formatNumber(factor.z_number, FACTOR_DECIMALS), numeric: true },
      ],
    })),
    emptyText: "No gas factors yet",
  });
}

/**
 * Render the prices tab.
 */
function renderPricesTab(meter, currency) {
  const unit = priceUnit(meter, currency);
  const costsOff = meter.costs_enabled ? null : "Costs are off for this meter. Prices are saved but ignored.";
  return renderEntryTable({
    notices: [hint(costsOff), warning(coverageWarning(meter, meter.prices, "costs"))],
    buttons: [{ kind: "price", label: "Add price", primary: true }],
    headers: ["Valid from", "Plan", { label: "Price", numeric: true }, { label: "Base fee", numeric: true }],
    rows: newestFirst(meter.prices).map((price) => ({
      kind: "price",
      id: price.id,
      cells: [
        formatDate(price.valid_from),
        escapeHtml(price.plan_name),
        {
          html: `${formatNumber(toDisplayPrice(price.unit_price, meter), MIN_PRICE_DECIMALS, unit.decimals)} ${escapeHtml(unit.label)}`,
          numeric: true,
        },
        { html: `${formatNumber(price.base_fee, FEE_DECIMALS)} ${escapeHtml(currency)} / ${price.base_fee_period ?? "month"}`, numeric: true },
      ],
    })),
    emptyText: "No prices yet",
  });
}

/**
 * Render notices, add buttons and a table with edit and delete actions per row.
 */
function renderEntryTable({ notices = [], buttons, headers, rows, emptyText }) {
  const buttonHtml = buttons
    .map((button) => {
      const attributes = button.action
        ? `data-action="${button.action}"`
        : `data-action="add-entry" data-kind="${button.kind}"`;
      return `<button class="${button.primary ? "primary" : ""}" ${attributes}>${button.label}</button>`;
    })
    .join("");
  const table = rows.length
    ? `<div class="table-wrap"><table>
        <thead><tr>${headers.map(renderHeader).join("")}<th></th></tr></thead>
        <tbody>${rows.map(renderRow).join("")}</tbody>
      </table></div>`
    : `<div class="empty">${emptyText}</div>`;
  return `${notices.join("")}<div class="actions">${buttonHtml}</div>${table}`;
}

/**
 * Render a table header cell from a label or a column definition.
 */
function renderHeader(header) {
  const column = typeof header === "string" ? { label: header } : header;
  return `<th class="${column.numeric ? "number" : ""}">${column.label}</th>`;
}

/**
 * Render a table row with its cells and the row actions.
 */
function renderRow(row) {
  const data = `data-kind="${row.kind}" data-id="${escapeHtml(row.id)}"`;
  const cells = row.cells
    .map((cell) => (typeof cell === "string" ? { html: cell } : cell))
    .map((cell) => `<td class="${cell.numeric ? "number" : ""}">${cell.html}</td>`)
    .join("");
  return `
    <tr>
      ${cells}
      <td class="row-actions">
        <button class="small" data-action="edit-entry" ${data}>Edit</button>
        <button class="small danger" data-action="delete-entry" ${data}>Delete</button>
      </td>
    </tr>`;
}

/**
 * Render the type label of a reading or a marked swap.
 */
function renderEntryType(entry) {
  return entry.kind === "swap" ? `<span class="badge">Meter swap</span>` : `<span class="muted">Reading</span>`;
}

/**
 * Render the value of a reading, or old and new value of a swap.
 */
function renderEntryValue(entry) {
  const value = entry.kind === "swap"
    ? `${formatNumber(entry.old_final, READING_DECIMALS)} → ${formatNumber(entry.new_start, READING_DECIMALS)}`
    : formatNumber(entry.value, READING_DECIMALS);
  return `${value} m³`;
}

/**
 * Return entries with a valid from date sorted newest first.
 */
function newestFirst(entries) {
  return [...entries].sort((a, b) => b.valid_from.localeCompare(a.valid_from));
}

/**
 * Render a warning notice, or nothing without a message.
 */
function warning(message) {
  return message ? `<div class="notice warning">${escapeHtml(message)}</div>` : "";
}

/**
 * Render an informational notice, or nothing without a message.
 */
function hint(message) {
  return message ? `<div class="notice">${escapeHtml(message)}</div>` : "";
}
