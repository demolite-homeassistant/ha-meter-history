import { escapeHtml, formatDate, formatNumber } from "./html.js";

export const METER_TYPE_LABELS = { gas: "Gas", water: "Water" };

const READING_DECIMALS = 3;

/**
 * Render the start page with one card per meter.
 */
export function renderMeterList(meters) {
  const header = `
    <div class="actions">
      <button class="primary" data-action="add-meter">Add meter</button>
    </div>`;
  if (meters.length === 0) {
    return `${header}<div class="card empty">No meters yet</div>`;
  }
  return `${header}<div class="grid">${meters.map(renderMeterCard).join("")}</div>`;
}

/**
 * Render the details card of one meter with the given key figures markup next to the details.
 */
export function renderMeterDetail(meter, keyFigures = "") {
  return `
    <div class="card narrow">
      <div class="detail-body">
        <div class="details">
          <span class="muted">Name</span><span>${escapeHtml(meter.name)}</span>
          <span class="muted">Type</span><span>${METER_TYPE_LABELS[meter.meter_type]}</span>
          <span class="muted">Meter number</span><span>${escapeHtml(meter.meter_number ?? "–")}</span>
          <span class="muted">Costs</span><span>${meter.costs_enabled ? "On" : "Off"}</span>
          <span class="muted">Latest reading</span><span>${renderLatestValue(meter)} ${renderLatestDate(meter)}</span>
        </div>
        ${keyFigures}
      </div>
      <div class="actions">
        <button class="danger" data-action="delete-meter">Delete meter</button>
        <button data-action="edit-meter">Edit</button>
      </div>
    </div>`;
}

/**
 * Render the error page shown when loading fails.
 */
export function renderLoadError(message) {
  return `<div class="card empty">Could not load meters: ${escapeHtml(message)}</div>`;
}

/**
 * Return the form fields for creating or editing a meter. The type is only selectable on creation.
 */
export function meterFields(meter) {
  const fields = [
    { name: "name", label: "Name", value: meter?.name ?? "" },
    { name: "meter_number", label: "Meter number (optional)", value: meter?.meter_number ?? "" },
    { name: "costs_enabled", label: "Calculate costs", type: "checkbox", value: meter?.costs_enabled ?? false },
  ];
  if (!meter) {
    const options = Object.entries(METER_TYPE_LABELS).map(([value, label]) => ({ value, label }));
    fields.splice(1, 0, { name: "meter_type", label: "Type", type: "select", value: "gas", options });
  }
  return fields;
}

/**
 * Render one clickable meter card.
 */
function renderMeterCard(meter) {
  const number = meter.meter_number ? ` · ${escapeHtml(meter.meter_number)}` : "";
  return `
    <button class="card meter-card" data-action="open-meter" data-id="${escapeHtml(meter.id)}">
      <div class="card-header">
        <div class="name">${escapeHtml(meter.name)}</div>
        ${renderLatestDate(meter)}
      </div>
      <div class="muted">${METER_TYPE_LABELS[meter.meter_type]}${number}</div>
      <div class="value">${renderLatestValue(meter)}</div>
    </button>`;
}

/**
 * Render the latest value, or a hint when there are no entries.
 */
function renderLatestValue(meter) {
  if (!meter.latest) {
    return `<span class="muted">No readings yet</span>`;
  }
  return `${formatNumber(meter.latest.value, READING_DECIMALS)} m³`;
}

/**
 * Render the date of the latest entry, or nothing when there are no entries.
 */
function renderLatestDate(meter) {
  return meter.latest ? `<span class="date">${formatDate(meter.latest.date)}</span>` : "";
}
