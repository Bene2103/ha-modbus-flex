"""The Modbus Flex integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from .const import CONF_DATAPOINTS, CONF_SLAVE_ID, DEFAULT_SLAVE_ID, PLATFORMS
from .coordinator import ModbusFlexCoordinator
from .dashboard import async_setup_dashboard

type ModbusFlexConfigEntry = ConfigEntry[ModbusFlexCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the dashboard resource and its data endpoint once."""
    await async_setup_dashboard(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ModbusFlexConfigEntry) -> bool:
    """Move the connection's unit ID into existing datapoints."""
    if entry.version > 2:
        return False

    if entry.version == 1:
        data = dict(entry.data)
        slave_id = data.pop(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)
        options = dict(entry.options)
        options[CONF_DATAPOINTS] = [
            {CONF_SLAVE_ID: slave_id, **datapoint}
            for datapoint in options.get(CONF_DATAPOINTS, [])
        ]
        hass.config_entries.async_update_entry(
            entry, data=data, options=options, version=2
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ModbusFlexConfigEntry) -> bool:
    """Set up Modbus Flex from a config entry."""
    coordinator = ModbusFlexCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ModbusFlexConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.async_shutdown()
    return unload_ok


async def _async_update_listener(
    hass: HomeAssistant, entry: ModbusFlexConfigEntry
) -> None:
    """Reload entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
