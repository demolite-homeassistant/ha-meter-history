const PREFIX = "meter_history";

export class MeterHistoryApi {
  #hass;

  set hass(hass) {
    this.#hass = hass;
  }

  /**
   * Load all meters with their entries and latest value.
   */
  async listMeters() {
    const result = await this.#call("meters/list");
    return result.meters;
  }

  /**
   * Create a meter from the given fields.
   */
  createMeter(fields) {
    return this.#call("meters/create", fields);
  }

  /**
   * Update the editable fields of a meter.
   */
  updateMeter(meterId, fields) {
    return this.#call("meters/update", { meter_id: meterId, ...fields });
  }

  /**
   * Delete a meter including its statistics.
   */
  deleteMeter(meterId) {
    return this.#call("meters/delete", { meter_id: meterId });
  }

  /**
   * Add an entry to a collection of a meter.
   */
  createEntry(kind, meterId, payload) {
    return this.#call(`${kind.collection}/create`, { meter_id: meterId, ...payload });
  }

  /**
   * Replace an entry of a collection of a meter.
   */
  updateEntry(kind, meterId, entryId, payload) {
    return this.#call(`${kind.collection}/update`, { meter_id: meterId, [kind.idKey]: entryId, ...payload });
  }

  /**
   * Remove an entry from a collection of a meter.
   */
  deleteEntry(kind, meterId, entryId) {
    return this.#call(`${kind.collection}/delete`, { meter_id: meterId, [kind.idKey]: entryId });
  }

  /**
   * Import many readings into a meter at once.
   */
  importReadings(meterId, readings) {
    return this.#call("readings/import", { meter_id: meterId, readings });
  }

  /**
   * Send one websocket command of this integration.
   */
  #call(command, payload = {}) {
    return this.#hass.callWS({ type: `${PREFIX}/${command}`, ...payload });
  }
}
