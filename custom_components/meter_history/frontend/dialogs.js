import { escapeHtml } from "./html.js";

/**
 * Show a modal form and resolve to true once the submit handler succeeded, or false when cancelled.
 * The submit handler receives whether a preview is shown and may return a preview object
 * to keep the dialog open with a new submit label.
 * Changing any field clears the preview again.
 */
export function openFormDialog(root, { title, message = "", fields = [], submitLabel, danger = false, onSubmit }) {
  const dialog = document.createElement("dialog");
  dialog.innerHTML = `
    <form method="dialog" novalidate>
      <h2>${escapeHtml(title)}</h2>
      ${message ? `<p>${escapeHtml(message)}</p>` : ""}
      ${fields.map(renderField).join("")}
      <div class="notice preview" hidden></div>
      <div class="error"></div>
      <div class="actions">
        <button type="button" value="cancel">Cancel</button>
        <button type="submit" class="primary ${danger ? "danger" : ""}">${escapeHtml(submitLabel)}</button>
      </div>
    </form>
  `;
  root.appendChild(dialog);

  return new Promise((resolve) => {
    let submitted = false;
    const form = dialog.querySelector("form");
    const errorBox = dialog.querySelector(".error");
    const submitButton = dialog.querySelector('button[type="submit"]');
    const previewBox = dialog.querySelector(".preview");
    const showPreview = (preview, label) => {
      previewBox.textContent = preview ?? "";
      previewBox.hidden = !preview;
      submitButton.textContent = label;
    };

    form.addEventListener("input", () => showPreview(null, submitLabel));
    dialog.querySelector('button[value="cancel"]').addEventListener("click", () => dialog.close());
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(submitted);
    });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      errorBox.textContent = "";
      submitButton.disabled = true;
      try {
        const outcome = await onSubmit(readValues(form, fields), { previewShown: !previewBox.hidden });
        if (outcome?.preview) {
          showPreview(outcome.preview, outcome.submitLabel ?? submitLabel);
          return;
        }
        submitted = true;
        dialog.close();
      } catch (err) {
        errorBox.textContent = err?.message ?? String(err);
      } finally {
        submitButton.disabled = false;
      }
    });

    dialog.showModal();
  });
}

/**
 * Ask for confirmation of a destructive action and run it when confirmed.
 */
export function openConfirmDialog(root, { title, message, confirmLabel, onConfirm }) {
  return openFormDialog(root, { title, message, submitLabel: confirmLabel, danger: true, onSubmit: onConfirm });
}

/**
 * Render the HTML of one form field.
 */
function renderField(field) {
  const id = `field-${field.name}`;
  if (field.type === "checkbox") {
    return `
      <div class="field checkbox">
        <input type="checkbox" id="${id}" name="${field.name}" ${field.value ? "checked" : ""}>
        <label for="${id}">${escapeHtml(field.label)}</label>
      </div>`;
  }
  return `
    <div class="field">
      <label for="${id}">${escapeHtml(field.label)}</label>
      ${renderControl(id, field)}
    </div>`;
}

/**
 * Render the input control matching the field type.
 */
function renderControl(id, field) {
  if (field.type === "select") {
    return renderSelect(id, field);
  }
  if (field.type === "textarea") {
    return `<textarea id="${id}" name="${field.name}" rows="${field.rows ?? 10}" spellcheck="false">${escapeHtml(field.value)}</textarea>`;
  }
  return renderInput(id, field);
}

/**
 * Render a select element with its options.
 */
function renderSelect(id, field) {
  const options = field.options
    .map((option) => `<option value="${escapeHtml(option.value)}" ${option.value === field.value ? "selected" : ""}>${escapeHtml(option.label)}</option>`)
    .join("");
  return `<select id="${id}" name="${field.name}">${options}</select>`;
}

/**
 * Render a text-like input element.
 */
function renderInput(id, field) {
  const inputMode = field.inputMode ? `inputmode="${field.inputMode}"` : "";
  return `<input type="${field.type ?? "text"}" id="${id}" name="${field.name}" value="${escapeHtml(field.value)}" ${inputMode} autocomplete="off">`;
}

/**
 * Read the current form values, returning booleans for checkboxes.
 */
function readValues(form, fields) {
  return Object.fromEntries(
    fields.map((field) => {
      const element = form.elements.namedItem(field.name);
      return [field.name, field.type === "checkbox" ? element.checked : element.value];
    }),
  );
}
