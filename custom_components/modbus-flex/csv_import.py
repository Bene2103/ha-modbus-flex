"""Read and validate dashboard CSV exports."""

import csv
import io
import json
import math
import re
from typing import Any
import uuid

import voluptuous as vol

from .config_flow import (
    _build_datapoint_schema,
    _extract_datapoint_payload,
    _validate_datapoint_input,
)
from .const import CONF_SELECT_OPTIONS, CONF_SLAVE_ID

MAX_CSV_SIZE = 1_000_000
CONFIG_FIELDS = (
    "byte_order", "scale", "offset", "device_class", "state_class", "icon",
    "min_value", "max_value", "step", CONF_SELECT_OPTIONS,
)
_COLUMNS = {
    "name": ("name",),
    CONF_SLAVE_ID: ("unit id", "unit-id", CONF_SLAVE_ID),
    "address": ("address", "adresse"),
    "register_type": ("register", "register_type"),
    "entity_type": ("entity", "entität", "entity_type"),
    "data_type": ("data type", "datentyp", "data_type"),
    "unit": ("unit", "einheit"),
    "configuration": ("configuration", "konfiguration"),
}
_CONFIG_FIELD_SET = frozenset(CONFIG_FIELDS)
_REQUIRED = {"name", CONF_SLAVE_ID, "address", "register_type", "entity_type", "data_type"}
_REGISTER_LABELS = {
    "holding register": "holding", "holding-register": "holding",
    "input register": "input", "input-register": "input",
}
_ENTITY_LABELS = {
    "zahl": "number", "auswahlliste": "select", "textsensor": "text_sensor",
    "text sensor": "text_sensor",
}
_ESCAPED_TEXT = re.compile(r"^'+(?=[\t\r\n]|\s*[=+\-@＝＋－＠])")


class CSVImportError(ValueError):
    """Describe a CSV error with an optional row and form field."""

    def __init__(
        self, code: str, row: int | None = None, field: str | None = None,
        reason: str | None = None,
    ) -> None:
        super().__init__(code)
        self.details = {"error": code, "row": row, "field": field, "reason": reason}


def _csv_rows(content: str):
    """Identify the delimiter and map localized headings to form field names."""
    for delimiter in (",", ";"):
        reader = csv.reader(
            io.StringIO(content.lstrip("\ufeff"), newline=""), delimiter=delimiter, strict=True
        )
        try:
            headings = [cell.strip().casefold() for cell in next(reader, [])]
        except csv.Error:
            continue
        columns = {}
        for field, labels in _COLUMNS.items():
            matches = [index for index, label in enumerate(headings) if label in labels]
            if len(matches) > 1:
                break
            if matches:
                columns[field] = matches[0]
        else:
            if _REQUIRED <= columns.keys():
                return reader, columns, len(headings)
    raise CSVImportError("csv_invalid_header")


def _datapoint_from_cells(
    cells: dict[str, str], schema: vol.Schema, line: int
) -> dict[str, Any]:
    """Normalize one CSV row with the regular datapoint validation."""
    additional = cells.pop("configuration", "")
    try:
        configuration = json.loads(additional) if additional else {}
        if not isinstance(configuration, dict) or configuration.keys() - _CONFIG_FIELD_SET:
            raise ValueError
    except (ValueError, RecursionError) as err:
        raise CSVImportError("csv_invalid_row", line, "configuration") from err
    choices = configuration.pop(CONF_SELECT_OPTIONS, None)
    for field in ("name", "unit"):
        value = cells.get(field, "")
        if additional and _ESCAPED_TEXT.match(value):
            value = value[1:]
        cells[field] = value
    if cells["unit"] == "–":
        cells["unit"] = ""
    if not cells["name"].strip():
        raise CSVImportError("csv_invalid_row", line, "name")
    for field, labels in (("register_type", _REGISTER_LABELS), ("entity_type", _ENTITY_LABELS)):
        value = cells[field].strip().casefold()
        cells[field] = labels.get(value, value)
    cells["data_type"] = cells["data_type"].strip().casefold()

    try:
        values = schema({**configuration, **cells})
    except (vol.Invalid, OverflowError) as err:
        field = str(err.path[0]) if isinstance(err, vol.Invalid) and err.path else None
        raise CSVImportError("csv_invalid_row", line, field) from err
    for field in ("scale", "offset", "min_value", "max_value", "step"):
        if not math.isfinite(values[field]):
            raise CSVImportError("csv_invalid_row", line, field)
    values[CONF_SELECT_OPTIONS] = choices
    errors, options = _validate_datapoint_input(values)
    if errors:
        field, reason = next(iter(errors.items()))
        raise CSVImportError("csv_invalid_row", line, field, reason)
    return _extract_datapoint_payload(uuid.uuid4().hex[:8], values, options)


def parse_datapoints(content: str) -> list[dict[str, Any]]:
    """Read the entire file before making any configuration changes."""
    reader, columns, width = _csv_rows(content)
    schema = _build_datapoint_schema()
    datapoints = []
    try:
        for row in reader:
            if not any(cell.strip() for cell in row):
                continue
            if len(row) != width:
                raise CSVImportError("csv_invalid_row", reader.line_num)
            cells = {field: row[index] for field, index in columns.items()}
            datapoints.append(_datapoint_from_cells(cells, schema, reader.line_num))
    except csv.Error as err:
        raise CSVImportError("csv_invalid_row", reader.line_num) from err
    if not datapoints:
        raise CSVImportError("csv_empty")
    return datapoints


def new_datapoints(
    existing: list[dict[str, Any]], incoming: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Skip exact duplicates so an import can be retried without adding copies."""
    def fingerprint(point: dict[str, Any]) -> str:
        return json.dumps({key: value for key, value in point.items() if key != "id"}, sort_keys=True)

    seen = {fingerprint(point) for point in existing}
    added = []
    for point in incoming:
        key = fingerprint(point)
        if key not in seen:
            seen.add(key)
            added.append(point)
    return added
