"""Config flow and options flow for Modbus Flex."""

from __future__ import annotations

import re
from typing import Any
import uuid

from homeassistant.components.number.const import DEVICE_CLASS_UNITS as NUMBER_CLASS_UNITS
from homeassistant.components.number.const import NumberDeviceClass
from homeassistant.components.sensor.const import (
    DEVICE_CLASS_STATE_CLASSES,
    DEVICE_CLASS_UNITS as SENSOR_CLASS_UNITS,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers.selector import IconSelector, ObjectSelector, SelectSelector, TextSelector
import voluptuous as vol

from .const import (
    CONF_DATAPOINTS,
    CONF_SCAN_INTERVAL,
    CONF_SELECT_OPTIONS,
    CONF_SLAVE_ID,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_SLAVE_ID,
    DOMAIN,
    ENTITY_TYPE_NUMBER,
    ENTITY_TYPE_SELECT,
    ENTITY_TYPE_SENSOR,
    ENTITY_TYPE_TEXT_SENSOR,
    ORDER_BIG,
    REG_HOLDING,
    REG_INPUT,
    SUPPORTED_BYTE_ORDERS,
    SUPPORTED_DATA_TYPES,
    SUPPORTED_ENTITY_TYPES,
    TYPE_FLOAT32,
    TYPE_UINT16,
)
from .coordinator import encode_registers


_SENSOR_CLASSES = {device_class.value for device_class in SensorDeviceClass} - {
    "date", "enum", "timestamp", "uptime"
}
_NUMBER_CLASSES = {device_class.value for device_class in NumberDeviceClass}
_NO_CLASS = "none"


DEVICE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME, default="Modbus TCP"): str,
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=3600)
        ),
    }
)


try:
    _SELECT_OPTIONS_SELECTOR = ObjectSelector(
        {
            "translation_key": CONF_SELECT_OPTIONS,
            "multiple": True,
            "label_field": "label",
            "description_field": "value",
            "fields": {
                "value": {"label": "Register value", "required": True, "selector": {"text": {}}},
                "label": {"label": "Option name", "required": True, "selector": {"text": {}}},
            },
        }
    )
except vol.Invalid:
    # Home Assistant versions before 2025.7 only support plain object selectors.
    _SELECT_OPTIONS_SELECTOR = TextSelector({"multiline": True})


def _option_rows(value: Any) -> list[Any]:
    """Convert the legacy text editor's lines to structured options."""
    if isinstance(value, str):
        return [
            {"value": raw, "label": label}
            for line in value.splitlines()
            if line.strip()
            for raw, _, label in (line.partition("="),)
        ]
    return value if isinstance(value, list) else []


def _select_options_default(defaults: dict[str, Any]) -> list[dict[str, str]] | str:
    """Prepare saved options for the configured editor."""
    rows = [
        row for row in _option_rows(defaults.get(CONF_SELECT_OPTIONS))
        if isinstance(row, dict)
    ]
    if isinstance(_SELECT_OPTIONS_SELECTOR, TextSelector):
        return "\n".join(f"{row.get('value', '')} = {row.get('label', '')}" for row in rows)
    return [
        {"value": str(row.get("value", "")), "label": row.get("label", "")}
        for row in rows
    ]


def _parse_select_options(user_input: dict[str, Any]) -> list[dict[str, Any]]:
    """Validate labels, unique raw values, and the selected register format."""
    rows = _option_rows(user_input.get(CONF_SELECT_OPTIONS))
    if not rows:
        raise ValueError("select_options_required")
    options: list[dict[str, Any]] = []
    labels: set[str] = set()
    values: set[int] = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("label"), str):
            raise ValueError("invalid_select_option")
        label = row["label"].strip()
        token = str(row.get("value", "")).strip()
        if not label or not re.fullmatch(r"[+-]?(?:0[xX][0-9a-fA-F]+|[0-9]+)", token):
            raise ValueError("invalid_select_option")
        base = 16 if token.lstrip("+-").lower().startswith("0x") else 10
        try:
            value = int(token, base)
            encode_registers(value, user_input["data_type"], user_input["byte_order"])
        except ValueError as err:
            raise ValueError("select_value_out_of_range") from err
        if value in values or label in labels:
            raise ValueError("duplicate_select_option")
        values.add(value)
        labels.add(label)
        options.append({"value": value, "label": label})
    return options


def _translated_select(key: str, values: list[str]) -> SelectSelector:
    """Build a select whose option labels follow the user's language."""
    return SelectSelector(
        {
            "translation_key": key,
            "options": [
                {"value": value, "label": value.replace("_", " ").capitalize()}
                for value in values
            ],
            "mode": "dropdown",
        }
    )


def _optional_class(value: str | None) -> str | None:
    """Normalize an unset class from current or previously stored values."""
    return value if value and value != _NO_CLASS else None


def _build_datapoint_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    """Build schema for adding or editing a Modbus datapoint."""
    d = defaults or {}
    return vol.Schema(
        {
            vol.Required("name", default=d.get("name", "")): str,
            vol.Required(
                CONF_SLAVE_ID, default=d.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
            ): vol.All(vol.Coerce(int), vol.Range(min=0, max=255)),
            vol.Required("address", default=d.get("address", 0)): vol.All(
                vol.Coerce(int), vol.Range(min=0, max=65535)
            ),
            vol.Required(
                "register_type", default=d.get("register_type", REG_HOLDING)
            ): _translated_select("register_type", [REG_HOLDING, REG_INPUT]),
            vol.Required(
                "entity_type", default=d.get("entity_type", ENTITY_TYPE_SENSOR)
            ): _translated_select("entity_type", SUPPORTED_ENTITY_TYPES),
            vol.Optional(
                CONF_SELECT_OPTIONS, default=_select_options_default(d)
            ): _SELECT_OPTIONS_SELECTOR,
            vol.Optional(
                "device_class", default=_optional_class(d.get("device_class")) or _NO_CLASS
            ): _translated_select(
                "device_class", [_NO_CLASS, *sorted(_SENSOR_CLASSES | _NUMBER_CLASSES)]
            ),
            vol.Optional(
                "state_class", default=_optional_class(d.get("state_class")) or _NO_CLASS
            ): _translated_select(
                "state_class", [_NO_CLASS, *(value.value for value in SensorStateClass)]
            ),
            vol.Optional("icon", default=d.get("icon") or ""): IconSelector(),
            vol.Required(
                "data_type", default=d.get("data_type", TYPE_UINT16)
            ): vol.In(SUPPORTED_DATA_TYPES),
            vol.Required(
                "byte_order", default=d.get("byte_order", ORDER_BIG)
            ): _translated_select("byte_order", SUPPORTED_BYTE_ORDERS),
            vol.Required("scale", default=d.get("scale", 1.0)): vol.Coerce(float),
            vol.Required("offset", default=d.get("offset", 0.0)): vol.Coerce(float),
            vol.Optional("unit", default=d.get("unit") or ""): str,
            vol.Required("min_value", default=d.get("min_value", 0.0)): vol.Coerce(float),
            vol.Required("max_value", default=d.get("max_value", 100.0)): vol.Coerce(float),
            vol.Required("step", default=d.get("step", 1.0)): vol.All(
                vol.Coerce(float), vol.Range(min=0.0001)
            ),
        }
    )


def _extract_datapoint_payload(
    dp_id: str, user_input: dict[str, Any], select_options: list[dict[str, Any]]
) -> dict[str, Any]:
    """Normalize validated datapoint form input."""
    return {
        "id": dp_id,
        "name": user_input["name"].strip(),
        CONF_SLAVE_ID: int(user_input[CONF_SLAVE_ID]),
        "address": int(user_input["address"]),
        "register_type": user_input["register_type"],
        "entity_type": user_input["entity_type"],
        **({CONF_SELECT_OPTIONS: select_options} if select_options else {}),
        "device_class": _optional_class(user_input.get("device_class")),
        "state_class": _optional_class(user_input.get("state_class")),
        "icon": user_input.get("icon", "").strip() or None,
        "data_type": user_input["data_type"],
        "byte_order": user_input["byte_order"],
        "scale": float(user_input["scale"]),
        "offset": float(user_input["offset"]),
        "unit": user_input.get("unit", "").strip() or None,
        "min_value": float(user_input["min_value"]),
        "max_value": float(user_input["max_value"]),
        "step": float(user_input["step"]),
    }


def _validate_datapoint_input(
    user_input: dict[str, Any]
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """Validate logical constraints of a datapoint."""
    errors: dict[str, str] = {}
    entity_type = user_input["entity_type"]
    is_number = entity_type == ENTITY_TYPE_NUMBER
    is_select = entity_type == ENTITY_TYPE_SELECT
    uses_named_values = entity_type in (ENTITY_TYPE_SELECT, ENTITY_TYPE_TEXT_SENSOR)
    select_options: list[dict[str, Any]] = []
    if is_number and user_input["register_type"] != REG_HOLDING:
        errors["register_type"] = "number_requires_holding"
    if is_select and user_input["register_type"] != REG_HOLDING:
        errors["register_type"] = "select_requires_holding"
    if not uses_named_values and user_input["min_value"] >= user_input["max_value"]:
        errors["max_value"] = "max_must_exceed_min"

    device_class = _optional_class(user_input.get("device_class"))
    state_class = _optional_class(user_input.get("state_class"))
    unit = user_input.get("unit", "").strip() or None
    if state_class and entity_type != ENTITY_TYPE_SENSOR:
        errors["state_class"] = "state_class_sensor_only"
    if device_class and uses_named_values:
        errors["device_class"] = "device_class_entity_mismatch"
    elif device_class:
        classes = _NUMBER_CLASSES if is_number else _SENSOR_CLASSES
        class_units = NUMBER_CLASS_UNITS if is_number else SENSOR_CLASS_UNITS
        if device_class not in classes:
            errors["device_class"] = "device_class_entity_mismatch"
        elif device_class in class_units and unit not in class_units[device_class]:
            errors["unit"] = "unit_device_class_mismatch"

        allowed_states = DEVICE_CLASS_STATE_CLASSES.get(device_class)
        if (
            not is_number
            and state_class
            and allowed_states is not None
            and state_class not in allowed_states
        ):
            errors["state_class"] = "state_class_device_class_mismatch"
    if state_class == "measurement_angle" and entity_type == ENTITY_TYPE_SENSOR and unit != "°":
        errors["unit"] = "angle_requires_degrees"

    icon = user_input.get("icon", "").strip()
    if icon and not re.fullmatch(r"[a-z0-9_-]+:[a-z0-9_-]+", icon):
        errors["icon"] = "invalid_icon"
    if uses_named_values:
        if user_input["scale"] != 1.0 or user_input["offset"] != 0.0:
            errors["scale"] = "named_values_require_raw_values"
        if unit is not None:
            errors["unit"] = "named_values_no_unit"
        if user_input["data_type"] == TYPE_FLOAT32:
            errors["data_type"] = "named_values_require_integer"
        else:
            try:
                select_options = _parse_select_options(user_input)
            except ValueError as err:
                errors[CONF_SELECT_OPTIONS] = str(err)

    return errors, select_options


class ModbusFlexConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Modbus Flex."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return await self._async_create_device(user_input, [])
        return self.async_show_form(step_id="user", data_schema=DEVICE_SCHEMA)

    async def async_step_import(self, user_input: dict[str, Any]) -> ConfigFlowResult:
        """Create a Modbus connection with its validated CSV datapoints."""
        return await self._async_create_device(user_input, user_input[CONF_DATAPOINTS])

    async def _async_create_device(
        self, user_input: dict[str, Any], datapoints: list[dict[str, Any]]
    ) -> ConfigFlowResult:
        """Create a device and apply the same duplicate check for both flows."""
        host = user_input[CONF_HOST]
        port = user_input[CONF_PORT]
        await self.async_set_unique_id(f"{host}:{port}")
        self._abort_if_unique_id_configured()
        # Migrated entries keep their original unique IDs.
        if any(
            entry.data.get(CONF_HOST) == host and entry.data.get(CONF_PORT) == port
            for entry in self._async_current_entries()
        ):
            return self.async_abort(reason="already_configured")

        return self.async_create_entry(
            title=user_input[CONF_NAME],
            data={
                CONF_HOST: host,
                CONF_PORT: port,
                CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
            },
            options={
                CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                CONF_DATAPOINTS: datapoints,
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow."""
        return ModbusFlexOptionsFlow()


class ModbusFlexOptionsFlow(OptionsFlow):
    """Manage Modbus datapoints via UI options."""

    _editing_id: str | None = None

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show menu for managing datapoints."""
        return self.async_show_menu(
            step_id="init",
            menu_options=[
                "add_datapoint",
                "edit_datapoint",
                "remove_datapoint",
                "settings",
            ],
        )

    async def async_step_add_datapoint(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a new Modbus datapoint."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors, select_options = _validate_datapoint_input(user_input)
            if not errors:
                datapoints = list(self.config_entry.options.get(CONF_DATAPOINTS, []))
                datapoints.append(
                    _extract_datapoint_payload(uuid.uuid4().hex[:8], user_input, select_options)
                )
                return self.async_create_entry(
                    title="",
                    data={**self.config_entry.options, CONF_DATAPOINTS: datapoints},
                )

        return self.async_show_form(
            step_id="add_datapoint",
            data_schema=_build_datapoint_schema(user_input),
            errors=errors,
        )

    async def async_step_edit_datapoint(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Select an existing datapoint to edit."""
        datapoints = list(self.config_entry.options.get(CONF_DATAPOINTS, []))
        if not datapoints:
            return self.async_abort(reason="no_datapoints")

        if user_input is not None:
            self._editing_id = user_input["datapoint_id"]
            return await self.async_step_edit_datapoint_form()

        choices = {
            dp["id"]: (
                f"{dp['name']} ({dp[CONF_SLAVE_ID]}:{dp['address']}, "
                f"{dp.get('entity_type', ENTITY_TYPE_SENSOR)}, "
                f"{dp['data_type']})"
            )
            for dp in datapoints
        }
        schema = vol.Schema({vol.Required("datapoint_id"): vol.In(choices)})
        return self.async_show_form(step_id="edit_datapoint", data_schema=schema)

    async def async_step_edit_datapoint_form(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit fields of the selected datapoint."""
        datapoints = list(self.config_entry.options.get(CONF_DATAPOINTS, []))
        existing = next(
            (dp for dp in datapoints if dp["id"] == self._editing_id), None
        )
        if existing is None:
            return self.async_abort(reason="no_datapoints")

        errors: dict[str, str] = {}
        if user_input is not None:
            errors, select_options = _validate_datapoint_input(user_input)
            if not errors:
                updated_dp = _extract_datapoint_payload(existing["id"], user_input, select_options)
                updated_list = [
                    updated_dp if dp["id"] == existing["id"] else dp
                    for dp in datapoints
                ]
                return self.async_create_entry(
                    title="",
                    data={**self.config_entry.options, CONF_DATAPOINTS: updated_list},
                )

        form_defaults = user_input if user_input is not None else existing
        return self.async_show_form(
            step_id="edit_datapoint_form",
            data_schema=_build_datapoint_schema(form_defaults),
            errors=errors,
        )

    async def async_step_remove_datapoint(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Remove an existing Modbus datapoint."""
        datapoints = list(self.config_entry.options.get(CONF_DATAPOINTS, []))
        if not datapoints:
            return self.async_abort(reason="no_datapoints")

        if user_input is not None:
            remove_id = user_input["datapoint_id"]
            updated = [dp for dp in datapoints if dp["id"] != remove_id]
            return self.async_create_entry(
                title="",
                data={**self.config_entry.options, CONF_DATAPOINTS: updated},
            )

        choices = {
            dp["id"]: (
                f"{dp['name']} ({dp[CONF_SLAVE_ID]}:{dp['address']}, "
                f"{dp['register_type']})"
            )
            for dp in datapoints
        }
        schema = vol.Schema({vol.Required("datapoint_id"): vol.In(choices)})
        return self.async_show_form(step_id="remove_datapoint", data_schema=schema)

    async def async_step_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update polling interval."""
        current_interval = self.config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    **self.config_entry.options,
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=3600)
                )
            }
        )
        return self.async_show_form(step_id="settings", data_schema=schema)
