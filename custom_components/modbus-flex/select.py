"""Select platform for Modbus registers with named values."""

from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ModbusFlexConfigEntry
from .const import CONF_SELECT_OPTIONS, DOMAIN, ENTITY_TYPE_SELECT, REG_HOLDING
from .coordinator import ModbusFlexCoordinator, datapoint_unique_id


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusFlexConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Modbus Flex select entities from a config entry."""
    coordinator = entry.runtime_data
    async_add_entities([
        ModbusFlexSelect(coordinator, datapoint)
        for datapoint in coordinator.datapoints
        if datapoint.get("entity_type") == ENTITY_TYPE_SELECT
        and datapoint.get("register_type", REG_HOLDING) == REG_HOLDING
    ])


class ModbusFlexSelect(CoordinatorEntity[ModbusFlexCoordinator], SelectEntity):
    """Map named options to raw holding-register values."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: ModbusFlexCoordinator, datapoint: dict[str, Any]
    ) -> None:
        """Initialize the select."""
        super().__init__(coordinator)
        self._datapoint = datapoint
        self._dp_id: str = datapoint["id"]
        self._attr_name: str = datapoint["name"]
        self._attr_unique_id = datapoint_unique_id(
            coordinator.entry.entry_id, self._dp_id, ENTITY_TYPE_SELECT
        )
        self._attr_icon = datapoint.get("icon")
        self._values_by_label = {
            option["label"]: option["value"] for option in datapoint[CONF_SELECT_OPTIONS]
        }
        self._labels_by_value = {value: label for label, value in self._values_by_label.items()}
        self._attr_options = list(self._values_by_label)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=coordinator.entry.title,
            manufacturer="Modbus TCP",
            model="Modbus Flex",
        )

    @property
    def available(self) -> bool:
        """Return whether the latest update contains this register."""
        return super().available and self._dp_id in (self.coordinator.data or {})

    @property
    def current_option(self) -> str | None:
        """Return the option matching the last read register value."""
        value = (self.coordinator.data or {}).get(self._dp_id)
        return self._labels_by_value.get(value)

    async def async_select_option(self, option: str) -> None:
        """Write the selected option's raw value to the register."""
        await self.coordinator.async_write_datapoint(
            self._datapoint, self._values_by_label[option]
        )
