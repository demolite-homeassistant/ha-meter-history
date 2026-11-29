import { escapeHtml, formatNumber } from "./html.js";

const PALETTES = {
  light: ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
  dark: ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
};
const METRICS = {
  volume: { label: "m³", decimals: 1 },
  energy: { label: "kWh", decimals: 0 },
  cost: { label: null, decimals: 2 },
};
const WIDTH = 800;
const HEIGHT = 260;
const PAD = { top: 12, right: 12, bottom: 28, left: 52 };
const TICKS = 4;

/**
 * Return the metrics a meter offers in the year comparison.
 */
export function availableMetrics(meter) {
  return Object.keys(METRICS).filter((metric) => meter.monthly?.[metric]);
}

/**
 * Build everything needed to draw the comparison of one metric. Colours follow the year, not its position.
 */
export function buildChartModel(meter, metric, { dark, currency, hiddenYears = new Set() }) {
  const palette = dark ? PALETTES.dark : PALETTES.light;
  const years = Object.entries(meter.monthly?.[metric] ?? {})
    .map(([year, values]) => ({
      year: Number(year),
      values,
      color: palette[Number(year) % palette.length],
      visible: !hiddenYears.has(Number(year)),
    }))
    .sort((a, b) => a.year - b.year);
  const visibleValues = years.filter((year) => year.visible).flatMap((year) => year.values);
  const max = Math.max(0, ...visibleValues.filter((value) => value !== null));
  const definition = METRICS[metric];
  return {
    metric,
    years,
    visibleYears: years.filter((year) => year.visible),
    scaleMax: niceMax(max),
    unit: definition.label ?? currency,
    decimals: definition.decimals,
    months: monthNames(),
  };
}

/**
 * Render the comparison card with metric switch, legend, chart and optional table.
 */
export function renderYearChart(meter, model, showTable) {
  const switcher = availableMetrics(meter)
    .map((metric) => {
      const active = metric === model.metric ? "active" : "";
      const label = METRICS[metric].label ?? "Cost";
      return `<button class="segment ${active}" data-action="select-metric" data-metric="${metric}">${escapeHtml(label)}</button>`;
    })
    .join("");
  const body = model.years.length
    ? `${renderLegend(model)}<div class="chart-area">${renderSvg(model)}<div class="chart-tooltip" hidden></div></div>
       <div class="actions"><button class="small" data-action="toggle-table">${showTable ? "Hide table" : "Show table"}</button></div>
       ${showTable ? renderTable(model) : ""}`
    : `<div class="empty">Not enough readings for a comparison yet</div>`;
  return `
    <div class="card narrow year-chart">
      <div class="chart-header">
        <span class="chart-title">Year comparison</span>
        <div class="segments">${switcher}</div>
      </div>
      ${body}
    </div>`;
}

/**
 * Attach the crosshair and tooltip to a rendered chart card.
 */
export function bindYearChart(card, model) {
  const area = card?.querySelector(".chart-area");
  if (!area) {
    return;
  }
  const svg = area.querySelector("svg");
  const crosshair = svg.querySelector(".crosshair");
  const tooltip = area.querySelector(".chart-tooltip");

  svg.addEventListener("pointermove", (event) => {
    const month = monthAt(svg, event.clientX);
    const x = xOf(month);
    crosshair.setAttribute("x1", x);
    crosshair.setAttribute("x2", x);
    crosshair.removeAttribute("hidden");
    fillTooltip(tooltip, model, month);
    positionTooltip(tooltip, area, x / WIDTH);
  });
  svg.addEventListener("pointerleave", () => {
    crosshair.setAttribute("hidden", "");
    tooltip.hidden = true;
  });
}

/**
 * Return a rounded upper axis bound that gives readable tick steps.
 */
export function niceMax(max) {
  if (max <= 0) {
    return 1;
  }
  const rawStep = max / TICKS;
  const magnitude = 10 ** Math.floor(Math.log10(rawStep));
  const step = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((factor) => factor * magnitude).find((candidate) => candidate >= rawStep);
  return step * TICKS;
}

/**
 * Return the SVG path of one year, starting a new segment after each gap.
 */
export function linePath(values, scaleMax) {
  let path = "";
  let drawing = false;
  values.forEach((value, month) => {
    if (value === null) {
      drawing = false;
      return;
    }
    path += `${drawing ? "L" : "M"}${xOf(month).toFixed(1)},${yOf(value, scaleMax).toFixed(1)}`;
    drawing = true;
  });
  return path;
}

/**
 * Render the legend with one toggle button and line key per year.
 */
function renderLegend(model) {
  const items = model.years
    .map((year) => {
      const state = year.visible ? "" : "off";
      return `<button class="legend-item ${state}" data-action="toggle-year" data-year="${year.year}" aria-pressed="${year.visible}" title="Show or hide ${year.year}">
        <span class="line-key" style="background:${year.color}"></span>${year.year}
      </button>`;
    })
    .join("");
  return `<div class="legend">${items}</div>`;
}

/**
 * Render the SVG with grid, axes, one line per year and the hidden crosshair.
 */
function renderSvg(model) {
  const grid = Array.from({ length: TICKS + 1 }, (_, index) => {
    const value = (model.scaleMax / TICKS) * index;
    const y = yOf(value, model.scaleMax);
    return `<line class="grid" x1="${PAD.left}" x2="${WIDTH - PAD.right}" y1="${y}" y2="${y}"></line>
      <text class="axis-label" x="${PAD.left - 8}" y="${y + 4}" text-anchor="end">${formatNumber(value, 0, 1)}</text>`;
  }).join("");
  const months = model.months
    .map((name, month) => `<text class="axis-label" x="${xOf(month)}" y="${HEIGHT - 8}" text-anchor="middle">${escapeHtml(name)}</text>`)
    .join("");
  const lines = model.visibleYears.map((year) => renderYearLine(year, model.scaleMax)).join("");
  const label = `Monthly ${model.unit} per year`;
  return `
    <svg viewBox="0 0 ${WIDTH} ${HEIGHT}" role="img" aria-label="${escapeHtml(label)}">
      ${grid}${months}
      <line class="crosshair" y1="${PAD.top}" y2="${HEIGHT - PAD.bottom}" hidden></line>
      ${lines}
    </svg>`;
}

/**
 * Render the line and point markers of one year.
 */
function renderYearLine(year, scaleMax) {
  const points = year.values
    .map((value, month) => (value === null ? "" : `<circle class="point" cx="${xOf(month)}" cy="${yOf(value, scaleMax)}" r="4" fill="${year.color}"></circle>`))
    .join("");
  return `<path class="series" d="${linePath(year.values, scaleMax)}" stroke="${year.color}"></path>${points}`;
}

/**
 * Render all values as a table with one row per year.
 */
function renderTable(model) {
  const header = model.months.map((name) => `<th class="number">${escapeHtml(name)}</th>`).join("");
  const rows = model.visibleYears
    .map((year) => {
      const cells = year.values
        .map((value) => `<td class="number">${value === null ? "–" : formatNumber(value, model.decimals)}</td>`)
        .join("");
      return `<tr><td>${year.year}</td>${cells}</tr>`;
    })
    .join("");
  return `<div class="table-wrap"><table><thead><tr><th>${escapeHtml(model.unit)}</th>${header}</tr></thead><tbody>${rows}</tbody></table></div>`;
}

/**
 * Fill the tooltip with every year's value for one month, using text nodes only.
 */
function fillTooltip(tooltip, model, month) {
  tooltip.replaceChildren();
  const title = document.createElement("div");
  title.className = "tooltip-title";
  title.textContent = model.months[month];
  tooltip.appendChild(title);

  for (const year of [...model.visibleYears].reverse()) {
    const value = year.values[month];
    const row = document.createElement("div");
    row.className = "tooltip-row";
    const key = document.createElement("span");
    key.className = "line-key";
    key.style.background = year.color;
    const strong = document.createElement("strong");
    strong.textContent = value === null ? "–" : `${formatNumber(value, model.decimals)} ${model.unit}`;
    row.append(key, strong, document.createTextNode(` ${year.year}`));
    tooltip.appendChild(row);
  }
  tooltip.hidden = false;
}

/**
 * Place the tooltip beside the crosshair, flipping to the left in the right half.
 */
function positionTooltip(tooltip, area, ratio) {
  const left = ratio * area.clientWidth;
  const flip = ratio > 0.5;
  tooltip.style.left = flip ? "" : `${left + 12}px`;
  tooltip.style.right = flip ? `${area.clientWidth - left + 12}px` : "";
}

/**
 * Return the month index closest to a pointer position.
 */
function monthAt(svg, clientX) {
  const box = svg.getBoundingClientRect();
  const x = ((clientX - box.left) / box.width) * WIDTH;
  const step = (WIDTH - PAD.left - PAD.right) / 11;
  return Math.min(11, Math.max(0, Math.round((x - PAD.left) / step)));
}

/**
 * Return the x position of a month index.
 */
function xOf(month) {
  return PAD.left + ((WIDTH - PAD.left - PAD.right) / 11) * month;
}

/**
 * Return the y position of a value.
 */
function yOf(value, scaleMax) {
  return PAD.top + (HEIGHT - PAD.top - PAD.bottom) * (1 - value / scaleMax);
}

/**
 * Return the short month names in the user's locale.
 */
function monthNames() {
  return Array.from({ length: 12 }, (_, month) => new Date(2000, month, 1).toLocaleString(undefined, { month: "short" }));
}
