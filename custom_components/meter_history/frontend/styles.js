export const STYLES = `
  :host {
    display: block;
    min-height: 100vh;
    background: var(--primary-background-color);
    color: var(--primary-text-color);
    font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, sans-serif));
  }
  .toolbar {
    display: flex;
    align-items: center;
    height: var(--header-height, 56px);
    padding: 0 12px;
    gap: 12px;
    background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, var(--text-primary-color));
    border-bottom: var(--app-header-border-bottom, none);
    box-sizing: border-box;
  }
  .toolbar .title {
    flex: 1;
    font-size: 20px;
    font-weight: 400;
  }
  .content {
    max-width: 960px;
    margin: 0 auto;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  .card {
    background: var(--ha-card-background, var(--card-background-color));
    border-radius: var(--ha-card-border-radius, 12px);
    border: 1px solid var(--divider-color);
    padding: 16px;
  }
  .empty {
    text-align: center;
    color: var(--secondary-text-color);
    padding: 24px 16px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 16px;
  }
  .meter-card {
    cursor: pointer;
    text-align: left;
    font: inherit;
    color: inherit;
  }
  .meter-card:hover, .meter-card:focus-visible {
    border-color: var(--primary-color);
    outline: none;
  }
  .card.narrow {
    width: 100%;
    max-width: 800px;
    box-sizing: border-box;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 4px;
  }
  .meter-card .name {
    font-size: 18px;
  }
  .date {
    color: var(--secondary-text-color);
    opacity: 0.7;
    font-size: 13px;
    white-space: nowrap;
  }
  .muted {
    color: var(--secondary-text-color);
    font-size: 14px;
  }
  .value {
    font-size: 24px;
    margin-top: 12px;
  }
  .actions {
    display: flex;
    gap: 8px;
    justify-content: flex-end;
    flex-wrap: wrap;
  }
  .detail-body {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 16px 24px;
    margin-bottom: 16px;
  }
  .details {
    display: grid;
    grid-template-columns: max-content 1fr;
    gap: 8px 24px;
  }
  .key-figures {
    flex: 1 1 320px;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 8px;
  }
  .figure {
    border: 1px solid var(--divider-color);
    border-radius: 8px;
    padding: 8px 12px;
  }
  .figure-label, .figure-change {
    color: var(--secondary-text-color);
    font-size: 12px;
  }
  .figure-value {
    font-size: 18px;
    margin: 2px 0;
  }
  button {
    font: inherit;
    font-size: 14px;
    font-weight: 500;
    border-radius: 18px;
    padding: 8px 16px;
    cursor: pointer;
    border: 1px solid var(--primary-color);
    background: transparent;
    color: var(--primary-color);
  }
  button.primary {
    background: var(--primary-color);
    color: var(--text-primary-color);
  }
  button.danger {
    border-color: var(--error-color);
    color: var(--error-color);
  }
  button.danger.primary {
    background: var(--error-color);
    color: var(--text-primary-color);
  }
  button:disabled {
    opacity: 0.5;
    cursor: default;
  }
  .toolbar button {
    border: none;
    color: inherit;
    font-size: 20px;
    padding: 8px 12px;
  }
  .tabs {
    display: flex;
    gap: 4px;
    border-bottom: 1px solid var(--divider-color);
    margin: -8px -16px 16px;
    padding: 0 8px;
    overflow-x: auto;
  }
  .tabs .tab {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    color: var(--secondary-text-color);
    padding: 12px 12px 10px;
    white-space: nowrap;
  }
  .tabs .tab.active {
    color: var(--primary-color);
    border-bottom-color: var(--primary-color);
  }
  .notice {
    font-size: 14px;
    padding: 8px 12px;
    border-radius: 8px;
    margin-bottom: 12px;
    background: var(--secondary-background-color, var(--primary-background-color));
    color: var(--secondary-text-color);
  }
  .notice.warning {
    border-left: 4px solid var(--warning-color);
    color: var(--primary-text-color);
  }
  .table-wrap {
    overflow-x: auto;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 16px;
    font-size: 14px;
  }
  th {
    text-align: left;
    font-weight: 500;
    color: var(--secondary-text-color);
    padding: 8px 4px;
    border-bottom: 1px solid var(--divider-color);
  }
  td {
    padding: 6px 4px;
    border-bottom: 1px solid var(--divider-color);
    white-space: nowrap;
  }
  tr:last-child td {
    border-bottom: none;
  }
  .number {
    text-align: right;
  }
  .row-actions {
    text-align: right;
    width: 1%;
  }
  .badge {
    font-size: 12px;
    padding: 2px 8px;
    border-radius: 10px;
    background: var(--warning-color);
    color: var(--text-primary-color);
  }
  button.small {
    padding: 4px 10px;
    font-size: 13px;
    border-color: transparent;
  }
  .card .empty {
    padding: 16px 0 0;
  }
  .chart-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-bottom: 8px;
  }
  .chart-title {
    font-size: 16px;
  }
  .segments {
    display: flex;
    border: 1px solid var(--divider-color);
    border-radius: 18px;
    overflow: hidden;
  }
  .segments .segment {
    border: none;
    border-radius: 0;
    color: var(--secondary-text-color);
    padding: 6px 14px;
  }
  .segments .segment.active {
    background: var(--primary-color);
    color: var(--text-primary-color);
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 2px 8px;
    margin: 0 -6px 4px;
  }
  .legend-item {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    border: none;
    padding: 4px 6px;
    border-radius: 6px;
    color: var(--secondary-text-color);
    font-weight: 400;
    font-size: 13px;
  }
  .legend-item:hover {
    background: var(--secondary-background-color, rgba(127, 127, 127, 0.1));
  }
  .legend-item.off {
    opacity: 0.4;
    text-decoration: line-through;
  }
  .line-key {
    display: inline-block;
    width: 14px;
    height: 3px;
    border-radius: 2px;
  }
  .chart-area {
    position: relative;
  }
  .chart-area svg {
    display: block;
    width: 100%;
    height: auto;
    touch-action: pan-y;
  }
  .chart-area .grid {
    stroke: var(--divider-color);
    stroke-width: 1;
  }
  .chart-area .axis-label {
    fill: var(--secondary-text-color);
    font-size: 12px;
  }
  .chart-area .series {
    fill: none;
    stroke-width: 2;
    stroke-linejoin: round;
    stroke-linecap: round;
  }
  .chart-area .point {
    stroke: var(--ha-card-background, var(--card-background-color));
    stroke-width: 2;
  }
  .chart-area .crosshair {
    stroke: var(--secondary-text-color);
    stroke-width: 1;
  }
  .chart-area .crosshair[hidden] {
    display: none;
  }
  .chart-tooltip {
    position: absolute;
    top: 0;
    pointer-events: none;
    background: var(--card-background-color);
    border: 1px solid var(--divider-color);
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 13px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
    white-space: nowrap;
    z-index: 1;
  }
  .tooltip-title {
    color: var(--secondary-text-color);
    margin-bottom: 4px;
  }
  .tooltip-row {
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--secondary-text-color);
  }
  .tooltip-row strong {
    color: var(--primary-text-color);
    font-weight: 500;
  }
  dialog {
    border: none;
    border-radius: var(--ha-dialog-border-radius, 24px);
    background: var(--card-background-color);
    color: var(--primary-text-color);
    padding: 24px;
    width: min(420px, calc(100vw - 32px));
    box-sizing: border-box;
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.5);
  }
  dialog h2 {
    margin: 0 0 16px;
    font-size: 22px;
    font-weight: 400;
  }
  .field {
    display: flex;
    flex-direction: column;
    gap: 4px;
    margin-bottom: 16px;
  }
  .field.checkbox {
    flex-direction: row;
    align-items: center;
    gap: 8px;
  }
  .field label {
    font-size: 14px;
    color: var(--secondary-text-color);
  }
  textarea {
    font-family: var(--code-font-family, monospace);
    font-size: 13px;
    resize: vertical;
  }
  input, select, textarea {
    font: inherit;
    padding: 10px 12px;
    border-radius: 8px;
    border: 1px solid var(--divider-color);
    background: var(--secondary-background-color, var(--primary-background-color));
    color: var(--primary-text-color);
  }
  input[type="checkbox"] {
    width: 18px;
    height: 18px;
    accent-color: var(--primary-color);
  }
  .error {
    color: var(--error-color);
    font-size: 14px;
    margin-bottom: 16px;
    white-space: pre-line;
    max-height: 160px;
    overflow-y: auto;
  }
  .error:empty {
    display: none;
  }
`;
