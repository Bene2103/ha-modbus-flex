"""Number platform for writable Modbus Flex holding registers."""

from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.components.number.const import NumberDeviceClass
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ModbusFlexConfigEntry
from .const import DOMAIN, ENTITY_TYPE_NUMBER, REG_HOLDING
from .coordinator import ModbusFlexCoordinator, datapoint_unique_id


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusFlexConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Modbus Flex number entities from a config entry."""
    coordinator = entry.runtime_data
    entities = [
        ModbusFlexNumber(coordinator, dp)
        for dp in coordinator.datapoints
        if dp.get("entity_type") == ENTITY_TYPE_NUMBER
        and dp.get("register_type", REG_HOLDING) == REG_HOLDING
    ]
    async_add_entities(entities)


class ModbusFlexNumber(CoordinatorEntity[ModbusFlexCoordinator], NumberEntity):
    """Representation of a writable Modbus holding register."""

    _attr_has_entity_name = True
    _attr_mode = NumberMode.BOX

    def __init__(
        self, coordinator: ModbusFlexCoordinator, datapoint: dict[str, Any]
    ) -> None:
        """Initialize the number entity."""
        super().__init__(coordinator)
        self._datapoint = datapoint
        self._dp_id: str = datapoint["id"]
        self._attr_name: str = datapoint["name"]
        self._attr_unique_id = datapoint_unique_id(
            coordinator.entry.entry_id, self._dp_id, ENTITY_TYPE_NUMBER
        )
        self._attr_native_unit_of_measurement = datapoint.get("unit")
        if device_class := datapoint.get("device_class"):
            self._attr_device_class = NumberDeviceClass(device_class)
        self._attr_icon = datapoint.get("icon")
        self._attr_native_min_value = float(datapoint.get("min_value", 0.0))
        self._attr_native_max_value = float(datapoint.get("max_value", 100.0))
        self._attr_native_step = float(datapoint.get("step", 1.0))
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=coordinator.entry.title,
            manufacturer="Modbus TCP",
            model="Modbus Flex",
        )

    @property
    def available(self) -> bool:
        """Return whether the latest update contains this number's value."""
        return super().available and self._dp_id in (self.coordinator.data or {})

    @property
    def native_value(self) -> float | None:
        """Return the current scaled register value."""
        if not self.coordinator.data:
            return None
        val = self.coordinator.data.get(self._dp_id)
        return float(val) if val is not None else None

    async def async_set_native_value(self, value: float) -> None:
        """Write a new value to the holding register."""
        if not self._attr_native_min_value <= value <= self._attr_native_max_value:
            raise HomeAssistantError(
                f"Value {value} out of configured range "
                f"[{self._attr_native_min_value}, {self._attr_native_max_value}]."
            )
        await self.coordinator.async_write_datapoint(self._datapoint, value)
