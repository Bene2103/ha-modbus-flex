"""Serve the dashboard card and list its editable datapoints."""

from pathlib import Path
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import SOURCE_IGNORE, SOURCE_IMPORT, ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import voluptuous as vol

from .config_flow import DEVICE_SCHEMA
from .const import (
    CONF_DATAPOINTS,
    CONF_SLAVE_ID,
    DEFAULT_SLAVE_ID,
    DOMAIN,
    ENTITY_TYPE_SENSOR,
    ENTITY_TYPE_TEXT_SENSOR,
    REG_HOLDING,
    TYPE_UINT16,
)
from .coordinator import datapoint_unique_id
from .csv_import import (
    CONFIG_FIELDS,
    MAX_CSV_SIZE,
    CSVImportError,
    new_datapoints,
    parse_datapoints,
)


async def async_setup_dashboard(hass: HomeAssistant) -> None:
    """Register the static module and admin-only table data command."""
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/modbus_flex/modbus-flex-card.js",
                str(Path(__file__).with_name("modbus-flex-card.js")),
                False,
            )
        ]
    )
    websocket_api.async_register_command(hass, _async_list_datapoints)
    websocket_api.async_register_command(hass, _async_import_datapoints)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "modbus_flex/import_datapoints",
        vol.Required("csv"): vol.All(str, vol.Length(min=1, max=MAX_CSV_SIZE)),
        vol.Exclusive("entry_id", "target"): str,
        vol.Exclusive("device", "target"): DEVICE_SCHEMA,
    }
)
@websocket_api.async_response
async def _async_import_datapoints(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Validate a CSV and save all datapoints to the selected destination."""
    msg_id = msg["id"]
    try:
        incoming = await hass.async_add_executor_job(parse_datapoints, msg["csv"])
    except CSVImportError as err:
        connection.send_result(msg_id, err.details)
        return

    if "device" in msg:
        device = msg["device"]
        for field in (CONF_NAME, CONF_HOST):
            device[field] = device[field].strip()
            if not device[field]:
                connection.send_result(msg_id, {"error": "csv_invalid_device"})
                return
        added = new_datapoints([], incoming)
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_IMPORT},
            data={**device, CONF_DATAPOINTS: added},
        )
        if result["type"] != FlowResultType.CREATE_ENTRY:
            error = (
                "already_configured"
                if result.get("reason") == "already_configured"
                else "csv_device_failed"
            )
            connection.send_result(msg_id, {"error": error})
            return
        entry = result["result"]
    else:
        entry = hass.config_entries.async_get_entry(msg.get("entry_id", ""))
        if entry is None or entry.domain != DOMAIN or entry.source == SOURCE_IGNORE:
            connection.send_result(msg_id, {"error": "csv_device_missing"})
            return
        existing = entry.options.get(CONF_DATAPOINTS, [])
        added = new_datapoints(existing, incoming)
        if added:
            hass.config_entries.async_update_entry(
                entry, options={**entry.options, CONF_DATAPOINTS: [*existing, *added]}
            )
            if not entry.update_listeners and entry.disabled_by is None:
                hass.config_entries.async_schedule_reload(entry.entry_id)

    connection.send_result(msg_id, {
        "entry_id": entry.entry_id,
        "added": len(added),
        "skipped": len(incoming) - len(added),
    })


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "modbus_flex/datapoints"})
@callback
def _async_list_datapoints(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the Modbus Flex entries and the fields shown in the card."""
    registry = er.async_get(hass)
    connection.send_result(
        msg["id"],
        [
            {
                "id": entry.entry_id,
                "title": entry.title,
                "datapoints": [
                    _datapoint_row(registry, entry, datapoint)
                    for datapoint in entry.options.get(CONF_DATAPOINTS, [])
                ],
            }
            for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        ],
    )


def _datapoint_row(
    registry: er.EntityRegistry, entry: ConfigEntry, datapoint: dict[str, Any]
) -> dict[str, Any]:
    """Return the table fields and the registered entity ID, if available."""
    entity_type = datapoint.get("entity_type", ENTITY_TYPE_SENSOR)
    entity_domain = ENTITY_TYPE_SENSOR if entity_type == ENTITY_TYPE_TEXT_SENSOR else entity_type
    return {
        "id": datapoint["id"],
        "name": datapoint["name"],
        "slave_id": datapoint.get(
            CONF_SLAVE_ID, entry.data.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
        ),
        "address": datapoint["address"],
        "register_type": datapoint.get("register_type", REG_HOLDING),
        "entity_type": entity_type,
        "entity_id": registry.async_get_entity_id(
            entity_domain,
            DOMAIN,
            datapoint_unique_id(entry.entry_id, datapoint["id"], entity_domain),
        ),
        "data_type": datapoint.get("data_type", TYPE_UINT16),
        "unit": datapoint.get("unit"),
        "configuration": {
            field: datapoint[field] for field in CONFIG_FIELDS if datapoint.get(field) is not None
        },
    }
