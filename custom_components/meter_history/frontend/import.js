import { formatDate, parseDecimal } from "./html.js";

const SEPARATOR = /\s*;\s*|\s+/;
const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/;
const GERMAN_DATE = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/;

/**
 * Parse pasted lines of date and value into readings, collecting an error per faulty line.
 */
export function parseImportText(text) {
  const readings = [];
  const errors = [];
  const lineByDate = new Map();

  String(text ?? "").split(/\r?\n/).forEach((rawLine, index) => {
    const line = index + 1;
    if (!rawLine.trim()) {
      return;
    }
    try {
      const reading = parseLine(rawLine);
      ensureNewDate(reading.date, line, lineByDate);
      readings.push(reading);
    } catch (err) {
      errors.push({ line, message: err.message });
    }
  });

  return { readings, errors };
}

/**
 * Return a short summary of parsed readings for the preview.
 */
export function importSummary(readings) {
  const dates = readings.map((reading) => reading.date).sort();
  const count = `${readings.length} reading${readings.length === 1 ? "" : "s"}`;
  return `${count} found, from ${formatDate(dates[0])} to ${formatDate(dates.at(-1))}.`;
}

/**
 * Return all line errors as one message, one line per error.
 */
export function formatImportErrors(errors) {
  return errors.map((error) => `Line ${error.line}: ${error.message}`).join("\n");
}

/**
 * Parse one line into a reading or raise with a readable message.
 */
function parseLine(rawLine) {
  const parts = rawLine.trim().split(SEPARATOR);
  if (parts.length !== 2) {
    throw new Error("Expected a date and a value.");
  }
  return { date: parseImportDate(parts[0]), value: parseDecimal(parts[1], "Value") };
}

/**
 * Raise if the date already appeared on an earlier line, otherwise remember it.
 */
function ensureNewDate(isoDate, line, lineByDate) {
  if (lineByDate.has(isoDate)) {
    throw new Error(`Date already used on line ${lineByDate.get(isoDate)}.`);
  }
  lineByDate.set(isoDate, line);
}

/**
 * Parse a date in ISO or day.month.year format into an ISO date string.
 */
export function parseImportDate(text) {
  const iso = ISO_DATE.exec(text);
  const german = GERMAN_DATE.exec(text);
  const [year, month, day] = iso
    ? [iso[1], iso[2], iso[3]].map(Number)
    : german
      ? [german[3], german[2], german[1]].map(Number)
      : [];
  if (!year || !isRealDate(year, month, day)) {
    throw new Error(`"${text}" is not a valid date.`);
  }
  return `${year}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}

/**
 * Check that the parts form an existing calendar date.
 */
function isRealDate(year, month, day) {
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day;
}
