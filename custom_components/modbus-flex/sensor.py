"""Sensor platform for Modbus Flex."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import ModbusFlexConfigEntry
from .const import (
    CONF_SELECT_OPTIONS,
    DOMAIN,
    ENTITY_TYPE_NUMBER,
    ENTITY_TYPE_SELECT,
    ENTITY_TYPE_SENSOR,
    ENTITY_TYPE_TEXT_SENSOR,
)
from .coordinator import ModbusFlexCoordinator, datapoint_unique_id


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ModbusFlexConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Modbus Flex sensors from a config entry."""
    coordinator = entry.runtime_data
    entities = [
        ModbusFlexSensor(coordinator, dp)
        for dp in coordinator.datapoints
        if dp.get("entity_type") not in (ENTITY_TYPE_NUMBER, ENTITY_TYPE_SELECT)
    ]
    async_add_entities(entities)


class ModbusFlexSensor(CoordinatorEntity[ModbusFlexCoordinator], SensorEntity):
    """Representation of a dynamic Modbus register sensor."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: ModbusFlexCoordinator, datapoint: dict[str, Any]
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._dp_id: str = datapoint["id"]
        self._attr_name: str = datapoint["name"]
        self._attr_unique_id = datapoint_unique_id(
            coordinator.entry.entry_id, self._dp_id, ENTITY_TYPE_SENSOR
        )
        self._labels_by_value: dict[int, str] | None = None
        if datapoint.get("entity_type") == ENTITY_TYPE_TEXT_SENSOR:
            self._labels_by_value = {
                option["value"]: option["label"] for option in datapoint[CONF_SELECT_OPTIONS]
            }
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(self._labels_by_value.values())
        else:
            self._attr_native_unit_of_measurement = datapoint.get("unit")
            if device_class := datapoint.get("device_class"):
                self._attr_device_class = SensorDeviceClass(device_class)
            if state_class := datapoint.get("state_class"):
                self._attr_state_class = SensorStateClass(state_class)
        self._attr_icon = datapoint.get("icon")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.entry.entry_id)},
            name=coordinator.entry.title,
            manufacturer="Modbus TCP",
            model="Modbus Flex",
        )

    @property
    def available(self) -> bool:
        """Return whether the latest update contains this sensor's value."""
        return super().available and self._dp_id in (self.coordinator.data or {})

    @property
    def native_value(self) -> Any:
        """Return the sensor state."""
        value = (self.coordinator.data or {}).get(self._dp_id)
        if self._labels_by_value is not None:
            return self._labels_by_value.get(value)
        return value
