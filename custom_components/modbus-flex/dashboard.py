"""Serve the dashboard card and list its editable datapoints."""

from pathlib import Path
from typing import Any

from homeassistant.components import websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
import voluptuous as vol

from .const import (
    CONF_DATAPOINTS,
    CONF_SLAVE_ID,
    DEFAULT_SLAVE_ID,
    DOMAIN,
    ENTITY_TYPE_SENSOR,
    REG_HOLDING,
    TYPE_UINT16,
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


@websocket_api.require_admin
@websocket_api.websocket_command({vol.Required("type"): "modbus_flex/datapoints"})
@callback
def _async_list_datapoints(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the Modbus Flex entries and the fields shown in the card."""
    connection.send_result(
        msg["id"],
        [
            {
                "id": entry.entry_id,
                "title": entry.title,
                "datapoints": [
                    {
                        "id": datapoint["id"],
                        "name": datapoint["name"],
                        "slave_id": datapoint.get(
                            CONF_SLAVE_ID, entry.data.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
                        ),
                        "address": datapoint["address"],
                        "register_type": datapoint.get("register_type", REG_HOLDING),
                        "entity_type": datapoint.get("entity_type", ENTITY_TYPE_SENSOR),
                        "data_type": datapoint.get("data_type", TYPE_UINT16),
                        "unit": datapoint.get("unit"),
                    }
                    for datapoint in entry.options.get(CONF_DATAPOINTS, [])
                ],
            }
            for entry in hass.config_entries.async_entries(DOMAIN, include_ignore=False)
        ],
    )
