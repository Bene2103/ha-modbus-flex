const optionsPath = "config/config_entries/options/flow";
const fieldLabels = {
  name: "Name", slave_id: "Modbus unit ID", address: "Register address",
  register_type: "Register type", entity_type: "Entity type", data_type: "Data type",
  device_class: "Device class", state_class: "State class (sensors only)",
  icon: "Icon (e.g. mdi:thermometer)",
  byte_order: "Byte and word order", scale: "Scale factor", offset: "Offset",
  unit: "Unit", min_value: "Minimum value", max_value: "Maximum value", step: "Step size",
};
const errors = {
  number_requires_holding: "Writable data points require holding registers.",
  max_must_exceed_min: "The maximum value must be greater than the minimum value.",
  device_class_entity_mismatch: "This device class is unavailable for the selected entity type.",
  unit_device_class_mismatch: "Enter a unit that matches the device class, such as °C for temperature or kWh for energy.",
  state_class_sensor_only: "State classes are available only for sensors.",
  state_class_device_class_mismatch: "This state class is incompatible with the device class.",
  angle_requires_degrees: "Angle measurements require the unit °.",
  invalid_icon: "Enter an icon in prefix:name format, for example mdi:thermometer.",
  no_datapoints: "The data point is no longer available. Refresh the table.",
};

function button(text, onClick) {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = text;
  element.addEventListener("click", onClick);
  return element;
}

class ModbusFlexCard extends HTMLElement {
  constructor() {
    super();
    this.entries = [];
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>
        .content { padding: 16px; }
        h2 { font-size: 1.3rem; margin: 0 0 14px; }
        .toolbar, .actions, footer {
          display: flex; flex-wrap: wrap; align-items: center; gap: 8px;
        }
        .table { overflow-x: auto; margin-top: 12px; }
        table { border-collapse: collapse; width: 100%; text-align: start; }
        th, td { padding: 9px 10px; text-align: start; border-bottom: 1px solid var(--divider-color); }
        th { white-space: nowrap; color: var(--secondary-text-color); }
        td:last-child { white-space: nowrap; }
        button, select, input {
          box-sizing: border-box; font: inherit; color: inherit;
          background: var(--card-background-color, Canvas);
          border: 1px solid var(--divider-color, GrayText);
          border-radius: 6px; padding: 7px 10px;
        }
        button { cursor: pointer; min-height: 36px; }
        button:focus-visible, select:focus-visible, input:focus-visible {
          outline: 2px solid var(--primary-color); outline-offset: 2px;
        }
        button:disabled { opacity: .5; cursor: default; }
        .primary { background: var(--primary-color); color: var(--text-primary-color, white); }
        .error { color: var(--error-color, #b00020); }
        [hidden] { display: none !important; }
        dialog {
          box-sizing: border-box; width: min(94vw, 560px); max-height: 90dvh; overflow: auto;
          border: 1px solid var(--divider-color); border-radius: 14px; padding: 20px;
          background: var(--card-background-color, Canvas); color: var(--primary-text-color);
        }
        dialog::backdrop { background: rgb(0 0 0 / 55%); }
        .fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; }
        .fields label, .fields input, .fields select { display: block; width: 100%; }
        .fields input, .fields select { margin-top: 4px; }
        footer { justify-content: flex-end; margin-top: 16px; }
      </style>
      <ha-card>
        <div class="content">
          <h2></h2>
          <div class="toolbar" hidden>
            <label>Device <select class="entries"></select></label>
            <button type="button" class="primary add">Add</button>
            <button type="button" class="refresh">Refresh</button>
          </div>
          <p class="status" role="status" hidden></p>
          <div class="table" hidden>
            <table aria-label="Modbus data points">
              <thead><tr>
                <th scope="col">Name</th><th scope="col">Unit ID</th>
                <th scope="col">Address</th><th scope="col">Register</th>
                <th scope="col">Entity</th><th scope="col">Data type</th>
                <th scope="col">Unit</th><th scope="col">Actions</th>
              </tr></thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </ha-card>
      <dialog aria-labelledby="editor-title">
        <form>
          <h2 id="editor-title"></h2>
          <p class="question" hidden></p>
          <div class="fields"></div>
          <p class="error editor-error" role="alert" hidden></p>
          <footer>
            <button type="button" class="cancel">Cancel</button>
            <button type="submit" class="primary save">Save</button>
          </footer>
        </form>
      </dialog>
    `;
    this.$(".entries").addEventListener("change", (event) => {
      this.entryId = event.target.value;
      this.renderTable();
    });
    this.$(".refresh").addEventListener("click", () => this.loadEntries());
    this.$(".add").addEventListener("click", () => this.openEditor("add_datapoint"));
    this.$(".cancel").addEventListener("click", () => this.closeEditor());
    this.$("dialog").addEventListener("cancel", (event) => {
      event.preventDefault();
      if (!this.pending) this.closeEditor();
    });
    this.$("form").addEventListener("submit", (event) => {
      event.preventDefault();
      this.save();
    });
  }

  $(selector) {
    return this.shadowRoot.querySelector(selector);
  }

  setConfig(config) {
    this.$("h2").textContent = config.title ?? "Modbus data points";
    this.configured = true;
    this.initialize();
  }

  set hass(hass) {
    const connectionChanged = this._hass?.connection !== hass.connection;
    const adminChanged = this._hass?.user?.is_admin !== hass.user?.is_admin;
    this._hass = hass;
    if (connectionChanged || adminChanged) this.initialized = false;
    this.initialize();
  }

  connectedCallback() {
    this.initialize();
  }

  disconnectedCallback() {
    this.initialized = false;
    if (!this.pending) this.closeEditor();
  }

  initialize() {
    if (!this.isConnected || !this.configured || !this._hass?.user || this.initialized) return;
    this.initialized = true;
    if (this._hass.user.is_admin) {
      this.loadEntries();
    } else {
      this.entries = [];
      this.renderTable();
      this.status("Administrator access is required to manage data points.");
    }
  }

  status(message, error = false) {
    const status = this.$(".status");
    status.textContent = message;
    status.hidden = !message;
    status.classList.toggle("error", error);
  }

  async loadEntries() {
    const request = Symbol();
    this.listRequest = request;
    this.$(".toolbar").hidden = false;
    this.$(".refresh").disabled = true;
    this.$(".add").disabled = true;
    this.status("Loading data points…");
    try {
      const entries = await this._hass.callWS({ type: "modbus_flex/datapoints" });
      if (this.listRequest !== request || !this._hass.user.is_admin) return;
      this.entries = entries;
      this.entryId = entries.find((entry) => entry.id === this.entryId)?.id ?? entries[0]?.id;
      const select = this.$(".entries");
      select.replaceChildren(...entries.map((entry) => new Option(entry.title, entry.id)));
      select.value = this.entryId ?? "";
      this.renderTable();
    } catch (error) {
      if (this.listRequest === request) {
        this.entries = [];
        this.renderTable();
        this.status(error.message || "Could not load data points.", true);
      }
    } finally {
      if (this.listRequest === request) this.$(".refresh").disabled = false;
    }
  }

  renderTable() {
    const entry = this.entries.find(({ id }) => id === this.entryId);
    this.$(".toolbar").hidden = !this._hass.user.is_admin;
    this.$(".add").disabled = !entry;
    this.$(".entries").disabled = this.entries.length < 2;
    this.$(".table").hidden = !entry?.datapoints.length;
    const rows = this.$("tbody");
    rows.replaceChildren();
    this.status(!entry ? "No Modbus Flex devices are configured." :
      entry.datapoints.length ? "" : "This device has no data points.");

    for (const point of entry?.datapoints ?? []) {
      const row = rows.insertRow();
      for (const value of [
        point.name, point.slave_id, point.address, point.register_type,
        point.entity_type, point.data_type, point.unit,
      ]) {
        row.insertCell().textContent = value ?? "–";
      }
      const actions = document.createElement("div");
      actions.className = "actions";
      const edit = button("Edit", () => this.openEditor("edit_datapoint", point));
      const remove = button("Delete", () => this.openEditor("remove_datapoint", point));
      edit.setAttribute("aria-label", `Edit ${point.name}`);
      remove.setAttribute("aria-label", `Delete ${point.name}`);
      actions.append(edit, remove);
      row.insertCell().append(actions);
    }
  }

  async openEditor(action, point) {
    if (this.pending || this.$("dialog").open || !this.entryId) return;
    this.editor = { action, point, entryId: this.entryId };
    const deleting = action === "remove_datapoint";
    this.$("#editor-title").textContent = deleting ? "Delete data point" :
      point ? "Edit data point" : "Add data point";
    const question = this.$(".question");
    question.hidden = !deleting;
    question.textContent = deleting ? `Delete “${point.name}”?` : "";
    this.$(".save").textContent = deleting ? "Delete" : "Save";
    this.$(".fields").replaceChildren();
    this.editorError("");
    this.$("dialog").showModal();
    this.setPending(!deleting);
    if (deleting) return;

    try {
      let step = await this.startFlow();
      if (point) step = await this.flowStep({ datapoint_id: point.id });
      if (step.type !== "form") throw this.flowError(step);
      this.renderFields(step);
    } catch (error) {
      this.abortFlow();
      this.editorError(error.message || "Could not open the form.");
    } finally {
      this.setPending(false);
    }
  }

  async startFlow() {
    const flow = await this._hass.callApi("POST", optionsPath, { handler: this.editor.entryId });
    if (flow.type !== "menu") throw this.flowError(flow);
    this.flowId = flow.flow_id;
    return this.flowStep({ next_step_id: this.editor.action });
  }

  flowStep(data) {
    return this._hass.callApi("POST", `${optionsPath}/${encodeURIComponent(this.flowId)}`, data);
  }

  flowError(step) {
    return new Error(errors[step.reason] || "Could not save the change.");
  }

  renderFields(step) {
    const fields = this.$(".fields");
    fields.replaceChildren();
    this.schema = step.data_schema;
    for (const field of this.schema) {
      const label = document.createElement("label");
      label.textContent = fieldLabels[field.name] ?? field.name;
      const control = document.createElement(field.type === "select" ? "select" : "input");
      control.name = field.name;
      if (field.type === "select") {
        for (const [value, text] of field.options) control.add(new Option(text, value));
      } else if (field.type === "integer" || field.type === "float") {
        control.type = "number";
        control.step = field.type === "integer" ? "1" : "any";
        if (field.valueMin != null) control.min = field.valueMin;
        if (field.valueMax != null) control.max = field.valueMax;
      }
      control.required = Boolean(field.required);
      control.value = field.default ?? "";
      label.append(control);
      fields.append(label);
    }
    this.editorError(Object.values(step.errors ?? {}).map(
      (error) => errors[error] || "Check the form values."
    ).join(" "));
  }

  async save() {
    if (this.pending || !this.editor) return;
    const deleting = this.editor.action === "remove_datapoint";
    if (!deleting && !this.schema) return;
    const formData = new FormData(this.$("form"));
    this.setPending(true);
    this.editorError("");
    try {
      let result;
      if (deleting) {
        const step = await this.startFlow();
        if (step.type !== "form") throw this.flowError(step);
        result = await this.flowStep({ datapoint_id: this.editor.point.id });
      } else {
        const values = {};
        for (const field of this.schema) {
          const value = formData.get(field.name);
          values[field.name] = field.type === "integer" || field.type === "float" ? Number(value) : value;
        }
        result = await this.flowStep(values);
      }
      if (!deleting && result.type === "form") {
        this.renderFields(result);
        return;
      }
      if (result.type !== "create_entry") throw this.flowError(result);
      this.flowId = undefined;
      this.closeEditor();
      await this.loadEntries();
    } catch (error) {
      if (deleting) this.abortFlow();
      this.editorError(error.message || "Could not save the change.");
    } finally {
      this.setPending(false);
    }
  }

  setPending(pending) {
    this.pending = pending;
    this.$(".cancel").disabled = pending;
    this.$(".save").disabled = pending ||
      (!this.schema && this.editor?.action !== "remove_datapoint");
    if (!pending && !this.isConnected) this.closeEditor();
  }

  editorError(message) {
    const error = this.$(".editor-error");
    error.textContent = message;
    error.hidden = !message;
  }

  abortFlow() {
    if (!this.flowId) return;
    const path = `${optionsPath}/${encodeURIComponent(this.flowId)}`;
    this.flowId = undefined;
    this._hass.callApi("DELETE", path).catch(() => {});
  }

  closeEditor() {
    this.abortFlow();
    this.editor = undefined;
    this.schema = undefined;
    if (this.$("dialog").open) this.$("dialog").close();
  }

  getGridOptions() {
    return { columns: 12, rows: "auto" };
  }

  getCardSize() {
    return 3 + (this.entries.find(({ id }) => id === this.entryId)?.datapoints.length ?? 0);
  }
}

customElements.define("modbus-flex-card", ModbusFlexCard);
