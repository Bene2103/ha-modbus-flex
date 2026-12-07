const optionsPath = "config/config_entries/options/flow";
const fieldLabels = {
  name: "Name", slave_id: "Modbus unit ID", address: "Register address",
  register_type: "Register type", entity_type: "Entity type", data_type: "Data type",
  device_class: "Device class", state_class: "State class (sensors only)",
  icon: "Icon",
  select_options: "Named options",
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
  select_requires_holding: "Select entities require a holding register.",
  named_values_require_raw_values: "Named options use raw values. Set the scale to 1 and the offset to 0.",
  named_values_require_integer: "Choose an integer data type for named options.",
  named_values_no_unit: "Leave the unit empty when using named options.",
  select_options_required: "Add at least one named option.",
  invalid_select_option: "Each option needs a whole register value and a name.",
  select_value_out_of_range: "A value is outside the range of the selected data type.",
  duplicate_select_option: "Option values and names must be unique.",
  no_datapoints: "The data point is no longer available. Refresh the table.",
};
const germanText = {
  "Modbus data points": "Modbus-Datenpunkte",
  Device: "Gerät",
  Add: "Hinzufügen",
  Refresh: "Aktualisieren",
  "Export CSV": "CSV exportieren",
  "Import CSV": "CSV importieren",
  "CSV file": "CSV-Datei",
  Destination: "Zielgerät",
  "Create a new device": "Neues Gerät anlegen",
  "Device name": "Gerätename",
  "Host or IP address": "Hostname oder IP-Adresse",
  Port: "Port",
  "Polling interval (seconds)": "Abfrageintervall (Sekunden)",
  "Use a fresh export to include scaling, byte order, and named options.": "Nutze einen neuen Export, um Skalierung, Byte-Reihenfolge und benannte Optionen zu übernehmen.",
  "Configuration": "Konfiguration",
  "Could not import the CSV file.": "Die CSV-Datei konnte nicht importiert werden.",
  "Select a CSV file up to 1 MB.": "Wähle eine CSV-Datei bis 1 MB aus.",
  "The CSV header does not match a Modbus Flex export.": "Der CSV-Kopf passt zu keinem Modbus-Flex-Export.",
  "The CSV file contains no data points.": "Die CSV-Datei enthält keine Datenpunkte.",
  "Invalid data in CSV row {name}.": "Ungültige Daten in CSV-Zeile {name}.",
  "A device with this host and port already exists.": "Ein Gerät mit diesem Host und Port ist bereits eingerichtet.",
  "The selected device is no longer available.": "Das ausgewählte Gerät ist nicht mehr verfügbar.",
  "Enter a device name and host.": "Gib einen Gerätenamen und einen Hostnamen ein.",
  "Could not create the device.": "Das Gerät konnte nicht angelegt werden.",
  "Data points imported: {name}": "Importierte Datenpunkte: {name}",
  "Duplicates skipped: {name}": "Übersprungene Duplikate: {name}",
  Name: "Name",
  "Current value": "Aktueller Wert",
  "Unit ID": "Unit-ID",
  Address: "Adresse",
  Register: "Register",
  Entity: "Entität",
  "Data type": "Datentyp",
  Unit: "Einheit",
  Actions: "Aktionen",
  Cancel: "Abbrechen",
  Save: "Speichern",
  Edit: "Bearbeiten",
  Delete: "Löschen",
  "Edit {name}": "{name} bearbeiten",
  "Delete {name}": "{name} löschen",
  "Delete “{name}”?": "„{name}“ löschen?",
  "Administrator access is required to manage data points.": "Für die Datenpunktverwaltung sind Administratorrechte erforderlich.",
  "Loading data points…": "Datenpunkte werden geladen …",
  "Could not load data points.": "Die Datenpunkte konnten nicht geladen werden.",
  "No Modbus Flex devices are configured.": "Es ist kein Modbus-Flex-Gerät eingerichtet.",
  "This device has no data points.": "Dieses Gerät hat noch keine Datenpunkte.",
  "Delete data point": "Datenpunkt löschen",
  "Edit data point": "Datenpunkt bearbeiten",
  "Add data point": "Datenpunkt hinzufügen",
  "Could not open the form.": "Das Formular konnte nicht geöffnet werden.",
  "Could not save the change.": "Die Änderung konnte nicht gespeichert werden.",
  "Check the form values.": "Überprüfe die Eingaben.",
  "Add option": "Option hinzufügen",
  "Register value": "Registerwert",
  "Option name": "Optionsname",
  "Remove option": "Option entfernen",
  "Enter decimal or hexadecimal register values, such as 0 or 0xD4.": "Gib dezimale oder hexadezimale Registerwerte ein, etwa 0 oder 0xD4.",
};
const suggestedIcons = [
  "mdi:thermometer", "mdi:water", "mdi:fire", "mdi:heat-pump",
  "mdi:solar-power", "mdi:lightning-bolt", "mdi:counter", "mdi:gauge",
  "mdi:fan", "mdi:flash", "mdi:percent", "mdi:clock-outline",
];

async function loadIconSelector() {
  if (customElements.get("ha-selector") || !window.loadCardHelpers) return;
  const helpers = await window.loadCardHelpers();
  // Loading a built-in card editor also loads Home Assistant's form selectors.
  helpers.createCardElement({ type: "button" });
  const buttonCard = await customElements.whenDefined("hui-button-card");
  await buttonCard.getConfigElement?.();
}

function usesNamedValues(entityType) {
  return entityType === "select" || entityType === "text_sensor";
}

function button(text, onClick) {
  const element = document.createElement("button");
  element.type = "button";
  element.textContent = text;
  element.addEventListener("click", onClick);
  return element;
}

function csvCell(value) {
  // Keep formula-like labels as text while preserving signed decimal values.
  const formulaLike = /^[\t\r\n]|^\s*[=+\-@＝＋－＠]/u.test(value.replace(/^'+/, ""));
  const decimal = /^[+-]?\d+(?:[.,]\d+)?$/.test(value);
  const text = formulaLike && !decimal ? "'" + value : value;
  return '"' + text.replaceAll('"', '""') + '"';
}

class ModbusFlexCard extends HTMLElement {
  constructor() {
    super();
    this.entries = [];
    this.valueCells = new Map();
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
        th .sort {
          display: inline-flex; align-items: center; gap: 5px;
          background: transparent; border: 0; padding: 0; font-weight: inherit;
        }
        th[aria-sort] .sort { color: var(--primary-text-color); }
        td:last-child { white-space: nowrap; }
        td.current-value { white-space: nowrap; font-variant-numeric: tabular-nums; }
        button, select, input, textarea {
          box-sizing: border-box; font: inherit; color: inherit;
          background: var(--card-background-color, Canvas);
          border: 1px solid var(--divider-color, GrayText);
          border-radius: 6px; padding: 7px 10px;
        }
        button { cursor: pointer; min-height: 36px; }
        button:focus-visible, select:focus-visible, input:focus-visible, textarea:focus-visible {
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
        .fields label, .fields input, .fields select, .fields textarea { display: block; width: 100%; }
        .fields input, .fields select, .fields textarea { margin-top: 4px; }
        .select-options { grid-column: 1 / -1; min-inline-size: 0; }
        fieldset.select-options { border: 1px solid var(--divider-color); border-radius: 6px; }
        .select-options p { margin: 0 0 8px; }
        .option-item { display: flex; flex-wrap: wrap; align-items: end; gap: 8px; margin-bottom: 8px; }
        .option-item label { flex: 1 1 120px; }
        footer { justify-content: flex-end; margin-top: 16px; }
      </style>
      <ha-card>
        <div class="content">
          <h2></h2>
          <div class="toolbar" hidden>
            <label><span data-translate>Device</span> <select class="entries"></select></label>
            <button type="button" class="primary add" data-translate>Add</button>
            <button type="button" class="refresh" data-translate>Refresh</button>
            <button type="button" class="export" data-translate disabled>Export CSV</button>
            <button type="button" class="import" data-translate>Import CSV</button>
          </div>
          <p class="status" role="status" hidden></p>
          <div class="table" hidden>
            <table aria-label="Modbus data points">
              <thead><tr>
                <th scope="col" data-sort="text"><button type="button" class="sort"><span data-translate>Name</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="value"><button type="button" class="sort"><span data-translate>Current value</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="number"><button type="button" class="sort"><span data-translate>Unit ID</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="number"><button type="button" class="sort"><span data-translate>Address</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="text"><button type="button" class="sort"><span data-translate>Register</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="text"><button type="button" class="sort"><span data-translate>Entity</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="text"><button type="button" class="sort"><span data-translate>Data type</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-sort="text"><button type="button" class="sort"><span data-translate>Unit</span><span aria-hidden="true">↕</span></button></th>
                <th scope="col" data-translate>Actions</th>
              </tr></thead>
              <tbody></tbody>
            </table>
          </div>
        </div>
      </ha-card>
      <dialog class="editor-dialog" aria-labelledby="editor-title">
        <form>
          <h2 id="editor-title"></h2>
          <p class="question" hidden></p>
          <div class="fields"></div>
          <p class="error editor-error" role="alert" hidden></p>
          <footer>
            <button type="button" class="cancel" data-translate>Cancel</button>
            <button type="submit" class="primary save">Save</button>
          </footer>
        </form>
      </dialog>
      <dialog class="import-dialog" aria-labelledby="import-title">
        <form>
          <h2 id="import-title" data-translate>Import CSV</h2>
          <p data-translate>Use a fresh export to include scaling, byte order, and named options.</p>
          <div class="fields">
            <label><span data-translate>CSV file</span><input name="file" type="file" accept=".csv,text/csv" required></label>
            <label><span data-translate>Destination</span><select name="target"></select></label>
          </div>
          <div class="fields import-device" hidden>
            <label><span data-translate>Device name</span><input name="name" value="Modbus TCP" required></label>
            <label><span data-translate>Host or IP address</span><input name="host" required></label>
            <label><span data-translate>Port</span><input name="port" type="number" min="1" max="65535" value="502" required></label>
            <label><span data-translate>Polling interval (seconds)</span><input name="scan_interval" type="number" min="1" max="3600" value="10" required></label>
          </div>
          <p class="error import-error" role="alert" hidden></p>
          <footer>
            <button type="button" class="import-cancel" data-translate>Cancel</button>
            <button type="submit" class="primary" data-translate>Import CSV</button>
          </footer>
        </form>
      </dialog>
    `;
    for (const element of this.shadowRoot.querySelectorAll("[data-translate]")) {
      element.dataset.translate = element.textContent;
    }
    for (const header of this.shadowRoot.querySelectorAll("th[data-sort]")) {
      header.querySelector("button").addEventListener("click", () => this.setSort(header));
    }
    this.$(".entries").addEventListener("change", (event) => {
      this.entryId = event.target.value;
      this.renderTable();
    });
    this.$(".refresh").addEventListener("click", () => this.loadEntries());
    this.$(".export").addEventListener("click", () => this.exportCsv());
    this.$(".import").addEventListener("click", () => this.openImport());
    this.$(".import-dialog [name=target]").addEventListener("change", () => this.updateImportTarget());
    this.$(".import-cancel").addEventListener("click", () => this.$(".import-dialog").close());
    this.$(".import-dialog").addEventListener("cancel", (event) => {
      if (this.importing) event.preventDefault();
    });
    this.$(".import-dialog form").addEventListener("submit", (event) => {
      event.preventDefault();
      this.importCsv();
    });
    this.$(".add").addEventListener("click", () => this.openEditor("add_datapoint"));
    this.$(".cancel").addEventListener("click", () => this.closeEditor());
    this.$(".editor-dialog").addEventListener("cancel", (event) => {
      event.preventDefault();
      if (!this.pending) this.closeEditor();
    });
    this.$(".editor-dialog form").addEventListener("submit", (event) => {
      event.preventDefault();
      this.save();
    });
  }

  $(selector) {
    return this.shadowRoot.querySelector(selector);
  }

  setConfig(config) {
    this.titleOverride = config.title;
    this.renderStaticText();
    this.configured = true;
    this.initialize();
  }

  set hass(hass) {
    const previousHass = this._hass;
    const connectionChanged = previousHass?.connection !== hass.connection;
    const adminChanged = previousHass?.user?.is_admin !== hass.user?.is_admin;
    const language = (hass.language || hass.locale?.language || "en").toLowerCase().split("-")[0];
    const languageChanged = this.language !== language;
    this._hass = hass;
    if (connectionChanged || adminChanged) this.stopWatchingEntityRegistry();
    if (languageChanged) {
      this.language = language;
      this.optionsLocalize = undefined;
      this.selectorLocalize = undefined;
      this.renderStaticText();
    }
    if (connectionChanged || adminChanged || languageChanged) this.initialized = false;
    this.initialize();
    const previousStates = !connectionChanged && !languageChanged && previousHass?.locale === hass.locale
      ? previousHass?.states : undefined;
    if (this.updateValues(previousStates) && this.sortHeader?.dataset.sort === "value") {
      this.sortRows();
    }
  }

  connectedCallback() {
    this.initialize();
  }

  disconnectedCallback() {
    this.initialized = false;
    this.stopWatchingEntityRegistry();
    if (!this.pending) this.closeEditor();
  }

  initialize() {
    if (!this.isConnected || !this.configured || !this._hass?.user || this.initialized) return;
    this.initialized = true;
    if (this._hass.user.is_admin) {
      this.translations = this.loadTranslations();
      this.watchEntityRegistry();
      this.loadEntries();
    } else {
      this.entries = [];
      this.renderTable();
      this.status(this.text("Administrator access is required to manage data points."));
    }
  }

  watchEntityRegistry() {
    const connection = this._hass.connection;
    if (this.registrySubscription || !connection?.subscribeEvents) return;
    const subscription = connection.subscribeEvents(({ data }) => {
      if (this.registrySubscription !== subscription) return;
      const needsRefresh = this.entries.some((entry) => entry.datapoints.some((point) =>
        (data.action === "create" && !point.entity_id) ||
        (data.action === "remove" && point.entity_id === data.entity_id) ||
        (data.old_entity_id && point.entity_id === data.old_entity_id)
      ));
      if (needsRefresh) this.loadEntries();
    }, "entity_registry_updated").catch(() => undefined);
    this.registrySubscription = subscription;
  }

  stopWatchingEntityRegistry() {
    this.registrySubscription?.then((unsubscribe) => unsubscribe?.()).catch(() => {});
    this.registrySubscription = undefined;
  }

  text(message, name) {
    const translated = this.language === "de" ? germanText[message] ?? message : message;
    return name === undefined ? translated : translated.replace("{name}", () => name);
  }

  renderStaticText() {
    this.$("h2").textContent = this.titleOverride ?? this.text("Modbus data points");
    this.$("table").setAttribute("aria-label", this.text("Modbus data points"));
    for (const element of this.shadowRoot.querySelectorAll("[data-translate]")) {
      element.textContent = this.text(element.dataset.translate);
    }
  }

  async loadTranslations() {
    const hass = this._hass;
    if (!hass.loadBackendTranslation) return;
    try {
      const [options, selectors] = await Promise.all([
        hass.loadBackendTranslation("options", "modbus_flex"),
        hass.loadBackendTranslation("selector", "modbus_flex"),
      ]);
      if (hass.language === this._hass.language && hass.connection === this._hass.connection) {
        this.optionsLocalize = options;
        this.selectorLocalize = selectors;
      }
    } catch {
      // The card retains its built-in labels if translations cannot be fetched.
    }
  }

  optionLabel(key, value, fallback = value) {
    const path = `component.modbus_flex.selector.${key}.options.${value}`;
    return this.selectorLocalize?.(path) || this._hass.localize?.(path) || fallback;
  }

  fieldLabel(name) {
    const path = `component.modbus_flex.options.step.add_datapoint.data.${name}`;
    return this.optionsLocalize?.(path) || this._hass.localize?.(path) || fieldLabels[name] || name;
  }

  errorLabel(code, category = "error") {
    const path = `component.modbus_flex.options.${category}.${code}`;
    return this.optionsLocalize?.(path) || this._hass.localize?.(path) || errors[code] ||
      this.text("Check the form values.");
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
    this.status(this.text("Loading data points…"));
    try {
      const entries = await this._hass.callWS({ type: "modbus_flex/datapoints" });
      await this.translations;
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
        this.status(error.message || this.text("Could not load data points."), true);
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
    this.$(".export").disabled = !entry?.datapoints.length;
    this.$(".table").hidden = !entry?.datapoints.length;
    const rows = this.$("tbody");
    rows.replaceChildren();
    this.valueCells.clear();
    this.status(!entry ? this.text("No Modbus Flex devices are configured.") :
      entry.datapoints.length ? "" : this.text("This device has no data points."));

    for (const point of entry?.datapoints ?? []) {
      const row = rows.insertRow();
      row.dataset.pointId = point.id;
      row.dataset.entityId = point.entity_id ?? "";
      row.dataset.entityType = point.entity_type;
      row.insertCell().textContent = point.name;
      const valueCell = row.insertCell();
      valueCell.className = "current-value";
      valueCell.textContent = "–";
      if (point.entity_id) this.valueCells.set(point.entity_id, valueCell);
      for (const value of [
        point.slave_id, point.address, this.optionLabel("register_type", point.register_type),
        this.optionLabel("entity_type", point.entity_type), point.data_type, point.unit,
      ]) {
        row.insertCell().textContent = value ?? "–";
      }
      const actions = document.createElement("div");
      actions.className = "actions";
      const edit = button(this.text("Edit"), () => this.openEditor("edit_datapoint", point));
      const remove = button(this.text("Delete"), () => this.openEditor("remove_datapoint", point));
      edit.setAttribute("aria-label", this.text("Edit {name}", point.name));
      remove.setAttribute("aria-label", this.text("Delete {name}", point.name));
      actions.append(edit, remove);
      row.insertCell().append(actions);
    }
    this.updateValues();
    this.sortRows();
  }

  exportCsv() {
    const body = this.$("tbody");
    if (!body.rows.length) return;

    const headings = this.shadowRoot.querySelectorAll("th[data-sort] [data-translate]");
    const columns = Array.from(headings, (heading) => heading.textContent);
    const entry = this.entries.find(({ id }) => id === this.entryId);
    const settings = new Map(entry.datapoints.map((point) => [String(point.id), point.configuration]));
    const rows = Array.from(body.rows, (row) => [
      ...columns.map((_, index) => row.cells[index].textContent),
      JSON.stringify(settings.get(row.dataset.pointId) ?? {}),
    ]);
    columns.push(this.text("Configuration"));
    const separator = this.language === "de" ? ";" : ",";
    const csv = [columns, ...rows].map((row) => row.map(csvCell).join(separator)).join("\r\n");
    const url = URL.createObjectURL(new Blob(["\uFEFF", csv, "\r\n"], {
      type: "text/csv;charset=utf-8",
    }));

    const device = this.$(".entries").selectedOptions[0].textContent;
    const name = device.replace(/[^\p{L}\p{N}._-]+/gu, "-").replace(/^[.-]+|[.-]+$/g, "");
    const link = document.createElement("a");
    link.href = url;
    link.download = name ? `modbus-flex-${name}.csv` : "modbus-flex.csv";
    this.shadowRoot.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  openImport() {
    const dialog = this.$(".import-dialog");
    const form = dialog.querySelector("form");
    form.reset();
    const target = form.elements.target;
    target.replaceChildren(
      ...this.entries.map((entry) => new Option(entry.title, entry.id)),
      new Option(this.text("Create a new device"), ""),
    );
    target.value = this.entryId ?? "";
    this.updateImportTarget();
    this.showImportError("");
    dialog.showModal();
  }

  updateImportTarget() {
    const form = this.$(".import-dialog form");
    const device = form.querySelector(".import-device");
    device.hidden = Boolean(form.elements.target.value);
    for (const input of device.querySelectorAll("input")) input.disabled = device.hidden;
  }

  showImportError(message) {
    const error = this.$(".import-error");
    error.textContent = message;
    error.hidden = !message;
  }

  importError(result) {
    if (result.error === "csv_invalid_row") {
      const row = this.text("Invalid data in CSV row {name}.", result.row);
      const field = result.field === "configuration" ? this.text("Configuration") :
        result.field ? this.fieldLabel(result.field) : "";
      const reason = result.reason ? this.errorLabel(result.reason) : "";
      return [row, field, reason].filter(Boolean).join(" ");
    }
    const messages = {
      csv_invalid_header: "The CSV header does not match a Modbus Flex export.",
      csv_empty: "The CSV file contains no data points.",
      csv_invalid_device: "Enter a device name and host.",
      csv_device_missing: "The selected device is no longer available.",
      csv_device_failed: "Could not create the device.",
      already_configured: "A device with this host and port already exists.",
    };
    return this.text(messages[result.error] ?? "Could not import the CSV file.");
  }

  async importCsv() {
    if (this.importing) return;
    const dialog = this.$(".import-dialog");
    const form = dialog.querySelector("form");
    const file = form.elements.file.files[0];
    if (!file?.size || file.size > 1000000) {
      this.showImportError(this.text("Select a CSV file up to 1 MB."));
      return;
    }
    const data = new FormData(form);
    const entryId = data.get("target");
    const destination = entryId ? { entry_id: entryId } : {
      device: {
        name: data.get("name").trim(), host: data.get("host").trim(),
        port: Number(data.get("port")), scan_interval: Number(data.get("scan_interval")),
      },
    };
    this.importing = true;
    const buttons = form.querySelectorAll("footer button");
    for (const button of buttons) button.disabled = true;
    this.showImportError("");
    try {
      const result = await this._hass.callWS({
        type: "modbus_flex/import_datapoints",
        csv: await file.text(),
        ...destination,
      });
      if (result.error) {
        this.showImportError(this.importError(result));
        return;
      }
      dialog.close();
      this.entryId = result.entry_id;
      await this.loadEntries();
      const messages = [this.text("Data points imported: {name}", result.added)];
      if (result.skipped) messages.push(this.text("Duplicates skipped: {name}", result.skipped));
      if (!this.$(".status").classList.contains("error")) this.status(messages.join(" · "));
    } catch {
      this.showImportError(this.text("Could not import the CSV file."));
    } finally {
      this.importing = false;
      for (const button of buttons) button.disabled = false;
    }
  }

  setSort(header) {
    if (this.sortHeader && this.sortHeader !== header) {
      this.sortHeader.removeAttribute("aria-sort");
      this.sortHeader.querySelector("[aria-hidden]").textContent = "↕";
    }
    const ascending = header.getAttribute("aria-sort") !== "ascending";
    header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    header.querySelector("[aria-hidden]").textContent = ascending ? "↑" : "↓";
    this.sortHeader = header;
    this.sortRows();
  }

  sortRows() {
    const header = this.sortHeader;
    if (!header) return;

    const body = this.$("tbody");
    const direction = header.getAttribute("aria-sort") === "ascending" ? 1 : -1;
    const collator = new Intl.Collator(this.language, { numeric: true, sensitivity: "base" });
    const rows = Array.from(body.rows, (row) => ({
      row,
      key: this.sortKey(row, header.cellIndex, header.dataset.sort),
    }));
    rows.sort((a, b) => {
      if (a.key == null) return b.key == null ? 0 : 1;
      if (b.key == null) return -1;
      if (typeof a.key !== typeof b.key) return typeof a.key === "number" ? -1 : 1;
      return direction * (typeof a.key === "number"
        ? a.key - b.key : collator.compare(a.key, b.key));
    });

    const focused = this.shadowRoot.activeElement;
    for (const [index, { row }] of rows.entries()) {
      if (body.rows[index] !== row) body.insertBefore(row, body.rows[index]);
    }
    if (focused && body.contains(focused) && this.shadowRoot.activeElement !== focused) {
      focused.focus({ preventScroll: true });
    }
  }

  sortKey(row, column, kind) {
    const text = row.cells[column].textContent;
    if (kind === "value") {
      const state = this._hass.states?.[row.dataset.entityId]?.state;
      if (!state?.trim() || state === "unknown" || state === "unavailable") return null;
      const numeric = Number(state);
      if (!usesNamedValues(row.dataset.entityType) && Number.isFinite(numeric)) return numeric;
      return text;
    }
    if (!text || text === "–") return null;
    return kind === "number" ? Number(text) : text;
  }

  updateValues(previousStates) {
    const hass = this._hass;
    let updated = false;
    for (const [entityId, cell] of this.valueCells) {
      const state = hass.states?.[entityId];
      if (previousStates && state === previousStates[entityId]) continue;
      updated = true;
      const value = state ? hass.formatEntityState?.(state) ?? state.state : "–";
      if (cell.textContent !== value) cell.textContent = value;
    }
    return updated;
  }

  async openEditor(action, point) {
    if (this.pending || this.$(".editor-dialog").open || !this.entryId) return;
    this.editor = { action, point, entryId: this.entryId };
    const deleting = action === "remove_datapoint";
    this.$("#editor-title").textContent = this.text(deleting ? "Delete data point" :
      point ? "Edit data point" : "Add data point");
    const question = this.$(".question");
    question.hidden = !deleting;
    question.textContent = deleting ? this.text("Delete “{name}”?", point.name) : "";
    this.$(".save").textContent = this.text(deleting ? "Delete" : "Save");
    this.$(".editor-dialog .fields").replaceChildren();
    this.editorError("");
    this.$(".editor-dialog").showModal();
    this.setPending(!deleting);
    if (deleting) return;

    try {
      let step = await this.startFlow();
      if (point) step = await this.flowStep({ datapoint_id: point.id });
      await this.translations;
      if (step.type !== "form") throw this.flowError(step);
      this.renderFields(step);
    } catch (error) {
      this.abortFlow();
      this.editorError(error.message || this.text("Could not open the form."));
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
    return new Error(step.reason ? this.errorLabel(step.reason, "abort") :
      this.text("Could not save the change."));
  }

  renderFields(step) {
    const fields = this.$(".editor-dialog .fields");
    fields.replaceChildren();
    this.schema = step.data_schema;
    for (const field of this.schema) {
      if (field.selector?.icon) {
        fields.append(this.renderIconField(field));
        continue;
      }
      if (field.name === "select_options" && field.selector?.object) {
        fields.append(this.renderSelectOptions(field.default ?? []));
        continue;
      }
      const label = document.createElement("label");
      label.textContent = this.fieldLabel(field.name);
      const selector = field.selector?.select;
      const control = document.createElement(
        selector || field.type === "select" ? "select" :
          field.selector?.text?.multiline ? "textarea" : "input"
      );
      if (field.name === "select_options") {
        label.classList.add("select-options");
        control.placeholder = "0 = Off\n1 = Auto";
        control.rows = 3;
      }
      control.name = field.name;
      if (selector) {
        for (const entry of selector.options) {
          const value = typeof entry === "string" ? entry : entry.value;
          const fallback = typeof entry === "string" ? entry : entry.label;
          control.add(new Option(this.optionLabel(selector.translation_key, value, fallback), value));
        }
      } else if (field.type === "select") {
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
    const typeControl = fields.querySelector('[name="entity_type"]');
    const options = fields.querySelector(".select-options");
    if (typeControl && options) {
      const updateVisibility = () => { options.hidden = !usesNamedValues(typeControl.value); };
      typeControl.addEventListener("change", updateVisibility);
      updateVisibility();
    }
    this.editorError(Object.values(step.errors ?? {}).map(
      (error) => this.errorLabel(error)
    ).join(" "));
  }

  renderSelectOptions(defaults) {
    const container = document.createElement("fieldset");
    container.className = "select-options";
    const legend = document.createElement("legend");
    legend.textContent = this.fieldLabel("select_options");
    const help = document.createElement("p");
    help.textContent = this.text("Enter decimal or hexadecimal register values, such as 0 or 0xD4.");
    const rows = document.createElement("div");
    const appendOption = (option = {}) => {
      const row = document.createElement("div");
      row.className = "option-item";
      for (const [field, label] of [["value", "Register value"], ["label", "Option name"]]) {
        const element = document.createElement("label");
        element.textContent = this.text(label);
        const input = document.createElement("input");
        input.dataset.optionField = field;
        input.value = option[field] ?? "";
        element.append(input);
        row.append(element);
      }
      row.append(button(this.text("Remove option"), () => row.remove()));
      rows.append(row);
      return row;
    };
    for (const option of defaults) appendOption(option);
    container.append(legend, help, rows, button(this.text("Add option"), () => {
      appendOption().querySelector("input").focus();
    }));
    return container;
  }

  renderIconField(field) {
    const wrapper = document.createElement("div");
    const label = document.createElement("label");
    const input = document.createElement("input");
    const suggestions = document.createElement("datalist");
    label.textContent = this.fieldLabel("icon");
    input.name = field.name;
    input.placeholder = "mdi:thermometer";
    input.value = field.default ?? "";
    suggestions.id = "modbus-flex-icon-suggestions";
    input.setAttribute("list", suggestions.id);
    for (const icon of suggestedIcons) suggestions.append(new Option(icon));
    label.append(input);
    wrapper.append(label, suggestions);

    loadIconSelector().then(() => {
      if (!wrapper.isConnected || !customElements.get("ha-selector")) return;
      const picker = document.createElement("ha-selector");
      picker.hass = this._hass;
      picker.selector = field.selector;
      picker.label = this.fieldLabel("icon");
      picker.required = false;
      picker.value = input.value;
      picker.addEventListener("value-changed", (event) => {
        input.value = event.detail.value ?? "";
        picker.value = input.value;
      });
      input.type = "hidden";
      input.hidden = true;
      wrapper.replaceChildren(picker, input);
    }).catch(() => {
      // The input and its suggestions remain available if the frontend cannot load the selector.
    });
    return wrapper;
  }

  async save() {
    if (this.pending || !this.editor) return;
    const deleting = this.editor.action === "remove_datapoint";
    if (!deleting && !this.schema) return;
    const formData = new FormData(this.$(".editor-dialog form"));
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
          if (field.name === "select_options") {
            if (!usesNamedValues(formData.get("entity_type"))) continue;
            if (field.selector?.object) {
              values[field.name] = Array.from(this.shadowRoot.querySelectorAll(".option-item"), (row) => ({
                value: row.querySelector('[data-option-field="value"]').value,
                label: row.querySelector('[data-option-field="label"]').value,
              }));
              continue;
            }
          }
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
      this.editorError(error.message || this.text("Could not save the change."));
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
    const dialog = this.$(".editor-dialog");
    if (dialog.open) dialog.close();
  }

  getGridOptions() {
    return { columns: 12, rows: "auto" };
  }

  getCardSize() {
    return 3 + (this.entries.find(({ id }) => id === this.entryId)?.datapoints.length ?? 0);
  }
}

customElements.define("modbus-flex-card", ModbusFlexCard);
