import { MeterHistoryApi } from "./api.js";
import { availableMetrics, bindYearChart, buildChartModel, renderYearChart } from "./chart.js";
import { openConfirmDialog, openFormDialog } from "./dialogs.js";
import { ENTRY_KINDS, findEntry } from "./entries.js";
import { formatDate } from "./html.js";
import { formatImportErrors, importSummary, parseImportText } from "./import.js";
import { renderKeyFigures } from "./key-figures.js";
import { loadHiddenYears, saveHiddenYears } from "./preferences.js";
import { STYLES } from "./styles.js";
import { availableTabs, renderTabs } from "./tabs.js";
import { meterFields, renderLoadError, renderMeterDetail, renderMeterList } from "./views.js";

class MeterHistoryPanel extends HTMLElement {
  #api = new MeterHistoryApi();
  #hass;
  #narrow = false;
  #meters = [];
  #selectedMeterId = null;
  #activeTab = "readings";
  #chartMetric = "volume";
  #chartTable = false;
  #hiddenYears = new Set();
  #darkMode = null;
  #loadError = null;
  #loadStarted = false;
  #elements = {};

  set hass(hass) {
    this.#hass = hass;
    this.#api.hass = hass;
    this.#updateMenuButton();
    this.#loadOnce();
    this.#rerenderOnThemeChange();
  }

  set narrow(narrow) {
    this.#narrow = narrow;
    this.#updateMenuButton();
  }

  set panel(_panel) {}

  connectedCallback() {
    if (this.shadowRoot) {
      return;
    }
    this.attachShadow({ mode: "open" });
    this.#renderLayout();
    this.#updateMenuButton();
    this.#loadOnce();
  }

  /**
   * Render the static layout and bind the click handler once.
   */
  #renderLayout() {
    this.shadowRoot.innerHTML = `
      <style>${STYLES}</style>
      <div class="toolbar">
        <ha-menu-button></ha-menu-button>
        <button data-action="back" title="Back" hidden>←</button>
        <div class="title">Meter History</div>
      </div>
      <div class="content"></div>
    `;
    this.#elements = {
      menuButton: this.shadowRoot.querySelector("ha-menu-button"),
      backButton: this.shadowRoot.querySelector('[data-action="back"]'),
      title: this.shadowRoot.querySelector(".title"),
      content: this.shadowRoot.querySelector(".content"),
    };
    this.shadowRoot.addEventListener("click", (event) => this.#handleClick(event));
    this.#renderContent();
  }

  /**
   * Render the current page into the content area.
   */
  #renderContent() {
    const { content, backButton, title } = this.#elements;
    if (!content) {
      return;
    }
    const meter = this.#selectedMeter();
    backButton.hidden = !meter;
    title.textContent = meter ? meter.name : "Meter History";

    if (this.#loadError) {
      content.innerHTML = renderLoadError(this.#loadError);
    } else if (meter) {
      const metric = this.#currentMetric(meter);
      const chart = this.#chartModel(meter, metric);
      const keyFigures = renderKeyFigures(meter, metric, { currency: this.#currency(), year: new Date().getFullYear() });
      content.innerHTML =
        renderMeterDetail(meter, keyFigures) +
        renderYearChart(meter, chart, this.#chartTable) +
        renderTabs(meter, this.#currentTab(meter), this.#currency());
      bindYearChart(content.querySelector(".year-chart"), chart);
    } else {
      content.innerHTML = renderMeterList(this.#meters);
    }
  }

  /**
   * Dispatch clicks on elements with a data-action attribute.
   */
  #handleClick(event) {
    const target = event.target.closest("[data-action]");
    if (!target || target.closest("dialog")) {
      return;
    }
    const actions = {
      "add-meter": () => this.#addMeter(),
      "open-meter": () => this.#openMeter(target.dataset.id),
      back: () => this.#openMeter(null),
      "edit-meter": () => this.#editMeter(),
      "delete-meter": () => this.#deleteMeter(),
      "select-tab": () => this.#selectTab(target.dataset.tab),
      "select-metric": () => this.#selectMetric(target.dataset.metric),
      "toggle-table": () => this.#toggleTable(),
      "toggle-year": () => this.#toggleYear(Number(target.dataset.year)),
      "import-readings": () => this.#importReadings(),
      "add-entry": () => this.#addEntry(ENTRY_KINDS[target.dataset.kind]),
      "edit-entry": () => this.#editEntry(ENTRY_KINDS[target.dataset.kind], target.dataset.id),
      "delete-entry": () => this.#deleteEntry(ENTRY_KINDS[target.dataset.kind], target.dataset.id),
    };
    actions[target.dataset.action]?.();
  }

  #openMeter(meterId) {
    this.#selectedMeterId = meterId;
    this.#activeTab = "readings";
    this.#hiddenYears = meterId ? loadHiddenYears(meterId) : new Set();
    this.#renderContent();
  }

  #selectMetric(metric) {
    this.#chartMetric = metric;
    this.#renderContent();
  }

  #toggleYear(year) {
    if (!this.#hiddenYears.delete(year)) {
      this.#hiddenYears.add(year);
    }
    saveHiddenYears(this.#selectedMeterId, this.#hiddenYears);
    this.#renderContent();
  }

  #toggleTable() {
    this.#chartTable = !this.#chartTable;
    this.#renderContent();
  }

  /**
   * Return the chosen metric, falling back to volume when the meter does not offer it.
   */
  #currentMetric(meter) {
    return availableMetrics(meter).includes(this.#chartMetric) ? this.#chartMetric : "volume";
  }

  /**
   * Build the year comparison for a metric.
   */
  #chartModel(meter, metric) {
    return buildChartModel(meter, metric, {
      dark: this.#isDark(),
      currency: this.#currency(),
      hiddenYears: this.#hiddenYears,
    });
  }

  #isDark() {
    return Boolean(this.#hass?.themes?.darkMode);
  }

  /**
   * Render again when Home Assistant switches between light and dark mode, so the chart colours follow.
   */
  #rerenderOnThemeChange() {
    const dark = this.#isDark();
    if (this.#darkMode !== null && this.#darkMode !== dark) {
      this.#darkMode = dark;
      this.#renderContent();
      return;
    }
    this.#darkMode = dark;
  }

  #selectTab(tab) {
    this.#activeTab = tab;
    this.#renderContent();
  }

  /**
   * Return the active tab, falling back to readings when it does not exist for this meter.
   */
  #currentTab(meter) {
    return availableTabs(meter).includes(this.#activeTab) ? this.#activeTab : "readings";
  }

  #currency() {
    return this.#hass?.config?.currency ?? "";
  }

  /**
   * Return the context passed to entry field builders.
   */
  #entryContext(meter) {
    return { meter, currency: this.#currency() };
  }

  async #addMeter() {
    await openFormDialog(this.shadowRoot, {
      title: "Add meter",
      fields: meterFields(null),
      submitLabel: "Create",
      onSubmit: async (values) => {
        await this.#api.createMeter({ ...values, meter_number: values.meter_number || null });
        await this.#reload();
      },
    });
  }

  async #editMeter() {
    const meter = this.#selectedMeter();
    await openFormDialog(this.shadowRoot, {
      title: "Edit meter",
      fields: meterFields(meter),
      submitLabel: "Save",
      onSubmit: async (values) => {
        await this.#api.updateMeter(meter.id, { ...values, meter_number: values.meter_number || null });
        await this.#reload();
      },
    });
  }

  async #deleteMeter() {
    const meter = this.#selectedMeter();
    const deleted = await openConfirmDialog(this.shadowRoot, {
      title: "Delete meter",
      message: `Delete "${meter.name}" with all readings, swaps, factors, prices and statistics? This cannot be undone.`,
      confirmLabel: "Delete",
      onConfirm: () => this.#api.deleteMeter(meter.id),
    });
    if (deleted) {
      this.#selectedMeterId = null;
      await this.#reload();
    }
  }

  async #addEntry(kind) {
    const meter = this.#selectedMeter();
    await openFormDialog(this.shadowRoot, {
      title: `Add ${kind.label}`,
      fields: kind.fields(null, this.#entryContext(meter)),
      submitLabel: "Add",
      onSubmit: async (values) => {
        await this.#api.createEntry(kind, meter.id, kind.payload(values, this.#entryContext(meter)));
        await this.#reload();
      },
    });
  }

  async #editEntry(kind, entryId) {
    const meter = this.#selectedMeter();
    await openFormDialog(this.shadowRoot, {
      title: `Edit ${kind.label}`,
      fields: kind.fields(findEntry(meter, kind, entryId), this.#entryContext(meter)),
      submitLabel: "Save",
      onSubmit: async (values) => {
        await this.#api.updateEntry(kind, meter.id, entryId, kind.payload(values, this.#entryContext(meter)));
        await this.#reload();
      },
    });
  }

  async #deleteEntry(kind, entryId) {
    const meter = this.#selectedMeter();
    const entry = findEntry(meter, kind, entryId);
    await openConfirmDialog(this.shadowRoot, {
      title: `Delete ${kind.label}`,
      message: `Delete the ${kind.label} from ${formatDate(entry[kind.dateKey])}?`,
      confirmLabel: "Delete",
      onConfirm: async () => {
        await this.#api.deleteEntry(kind, meter.id, entryId);
        await this.#reload();
      },
    });
  }

  async #importReadings() {
    const meter = this.#selectedMeter();
    await openFormDialog(this.shadowRoot, {
      title: "Import readings",
      message: "Paste one reading per line: date and value, separated by tab, semicolon or spaces.",
      fields: [{ name: "text", label: "Readings", type: "textarea", value: "" }],
      submitLabel: "Check",
      onSubmit: async ({ text }, { previewShown }) => {
        const { readings, errors } = parseImportText(text);
        if (errors.length) {
          throw new Error(formatImportErrors(errors));
        }
        if (readings.length === 0) {
          throw new Error("No readings found.");
        }
        if (!previewShown) {
          return { preview: importSummary(readings), submitLabel: `Import ${readings.length}` };
        }
        const result = await this.#api.importReadings(meter.id, readings);
        await this.#reload();
        this.#notify(`Imported ${result.imported} readings, skipped ${result.skipped} duplicates.`);
      },
    });
  }

  /**
   * Show a message in the Home Assistant toast.
   */
  #notify(message) {
    this.dispatchEvent(new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }));
  }

  /**
   * Load the meters the first time both the element and hass are ready.
   */
  #loadOnce() {
    if (this.#loadStarted || !this.#hass || !this.shadowRoot) {
      return;
    }
    this.#loadStarted = true;
    this.#reload();
  }

  /**
   * Fetch all meters from the server and render the current page.
   */
  async #reload() {
    try {
      this.#meters = await this.#api.listMeters();
      this.#loadError = null;
    } catch (err) {
      this.#loadError = err?.message ?? String(err);
    }
    this.#renderContent();
  }

  #selectedMeter() {
    return this.#meters.find((meter) => meter.id === this.#selectedMeterId) ?? null;
  }

  #updateMenuButton() {
    const { menuButton } = this.#elements;
    if (!menuButton) {
      return;
    }
    menuButton.hass = this.#hass;
    menuButton.narrow = this.#narrow;
  }
}

customElements.define("meter-history-panel", MeterHistoryPanel);
