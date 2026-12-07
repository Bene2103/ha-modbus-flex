"""DataUpdateCoordinator and Modbus TCP reader/writer."""

from datetime import timedelta
from inspect import signature
import logging
import struct
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pymodbus.client import AsyncModbusTcpClient

from .const import (
    CONF_DATAPOINTS,
    CONF_SCAN_INTERVAL,
    CONF_SLAVE_ID,
    DEFAULT_SCAN_INTERVAL,
    ENTITY_TYPE_SENSOR,
    ORDER_BIG,
    ORDER_LITTLE,
    ORDER_LITTLE_WORD_SWAP,
    ORDER_WORD_SWAP,
    REG_HOLDING,
    REG_INPUT,
    TYPE_FLOAT32,
    TYPE_INT16,
    TYPE_INT32,
    TYPE_UINT16,
    TYPE_UINT32,
)

_LOGGER = logging.getLogger(__name__)
ILLEGAL_DATA_ADDRESS = 0x02


def datapoint_unique_id(entry_id: str, datapoint_id: str, entity_type: str) -> str:
    """Return the stable Home Assistant unique ID for a datapoint entity."""
    suffix = "" if entity_type == ENTITY_TYPE_SENSOR else f"_{entity_type}"
    return f"{entry_id}_{datapoint_id}{suffix}"


def _register_count(data_type: str) -> int:
    """Return number of 16-bit registers for a data type."""
    if data_type in (TYPE_UINT32, TYPE_INT32, TYPE_FLOAT32):
        return 2
    return 1


def _swap_16bit_bytes(reg: int) -> int:
    """Swap high and low byte of a 16-bit word."""
    reg &= 0xFFFF
    return ((reg & 0x00FF) << 8) | ((reg & 0xFF00) >> 8)


def _decode_registers(
    registers: list[int], data_type: str, byte_order: str = ORDER_BIG
) -> float | int:
    """Decode raw 16-bit Modbus registers with configurable byte/word order."""
    if data_type in (TYPE_UINT16, TYPE_INT16):
        reg = registers[0] & 0xFFFF
        if byte_order in (ORDER_LITTLE, ORDER_LITTLE_WORD_SWAP):
            reg = _swap_16bit_bytes(reg)
        fmt = ">H" if data_type == TYPE_UINT16 else ">h"
        return struct.unpack(fmt, struct.pack(">H", reg))[0]

    if len(registers) < 2:
        raise ValueError(f"Expected 2 registers for {data_type}, got {len(registers)}")

    reg0 = registers[0] & 0xFFFF
    reg1 = registers[1] & 0xFFFF

    if byte_order in (ORDER_WORD_SWAP, ORDER_LITTLE_WORD_SWAP):
        words = (reg1, reg0)
    else:
        words = (reg0, reg1)

    endian = "<" if byte_order in (ORDER_LITTLE, ORDER_LITTLE_WORD_SWAP) else ">"
    fmt_map = {
        TYPE_UINT32: f"{endian}I",
        TYPE_INT32: f"{endian}i",
        TYPE_FLOAT32: f"{endian}f",
    }
    fmt = fmt_map.get(data_type)
    if fmt is None:
        raise ValueError(f"Unsupported data type: {data_type}")

    raw_bytes = struct.pack(">HH", words[0], words[1])
    value = struct.unpack(fmt, raw_bytes)[0]
    if data_type == TYPE_FLOAT32:
        return round(float(value), 4)
    return int(value)


def encode_registers(
    raw_value: float | int, data_type: str, byte_order: str = ORDER_BIG
) -> list[int]:
    """Encode a raw numeric value into 16-bit Modbus register words."""
    if data_type == TYPE_UINT16:
        val = int(round(raw_value))
        if not 0 <= val <= 0xFFFF:
            raise ValueError(f"uint16 value out of range: {val}")
        reg = val
        if byte_order in (ORDER_LITTLE, ORDER_LITTLE_WORD_SWAP):
            reg = _swap_16bit_bytes(reg)
        return [reg]

    if data_type == TYPE_INT16:
        val = int(round(raw_value))
        if not -32768 <= val <= 32767:
            raise ValueError(f"int16 value out of range: {val}")
        reg = struct.unpack(">H", struct.pack(">h", val))[0]
        if byte_order in (ORDER_LITTLE, ORDER_LITTLE_WORD_SWAP):
            reg = _swap_16bit_bytes(reg)
        return [reg]

    endian = "<" if byte_order in (ORDER_LITTLE, ORDER_LITTLE_WORD_SWAP) else ">"
    if data_type == TYPE_UINT32:
        val = int(round(raw_value))
        if not 0 <= val <= 0xFFFFFFFF:
            raise ValueError(f"uint32 value out of range: {val}")
        packed = struct.pack(f"{endian}I", val)
    elif data_type == TYPE_INT32:
        val = int(round(raw_value))
        if not -2147483648 <= val <= 2147483647:
            raise ValueError(f"int32 value out of range: {val}")
        packed = struct.pack(f"{endian}i", val)
    elif data_type == TYPE_FLOAT32:
        packed = struct.pack(f"{endian}f", float(raw_value))
    else:
        raise ValueError(f"Unsupported data type for write: {data_type}")

    w0, w1 = struct.unpack(">HH", packed)
    if byte_order in (ORDER_WORD_SWAP, ORDER_LITTLE_WORD_SWAP):
        return [w1, w0]
    return [w0, w1]


class ModbusFlexCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate Modbus register polling and writes for a config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.host: str = entry.data[CONF_HOST]
        self.port: int = entry.data[CONF_PORT]
        self._invalid_addresses: set[str] = set()

        scan_interval = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )
        self.client = AsyncModbusTcpClient(self.host, port=self.port, timeout=3)

        super().__init__(
            hass,
            _LOGGER,
            name=f"{entry.title} ({self.host}:{self.port})",
            update_interval=timedelta(seconds=scan_interval),
        )

    @property
    def datapoints(self) -> list[dict[str, Any]]:
        """Return configured datapoint definitions."""
        return list(self.entry.options.get(CONF_DATAPOINTS, []))

    async def _ensure_connected(self) -> None:
        """Ensure the TCP connection is established."""
        if not self.client.connected:
            connected = await self.client.connect()
            if not connected:
                raise UpdateFailed(f"Unable to connect to {self.host}:{self.port}")

    async def _call_modbus(self, method_name: str, slave_id: int, **kwargs: Any) -> Any:
        """Call pymodbus client method with version-compatible unit/device id kwarg."""
        method = getattr(self.client, method_name)
        # Older pymodbus versions accept extra kwargs and can ignore device_id.
        id_parameter = (
            "device_id" if "device_id" in signature(method).parameters else "slave"
        )
        return await method(**kwargs, **{id_parameter: slave_id})

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch all configured Modbus registers."""
        datapoints = self.datapoints
        if not datapoints:
            return {}

        try:
            await self._ensure_connected()

            results: dict[str, Any] = {}
            for dp in datapoints:
                dp_id: str = dp["id"]
                slave_id: int = dp[CONF_SLAVE_ID]
                address: int = int(dp["address"])
                reg_type: str = dp.get("register_type", REG_HOLDING)
                data_type: str = dp.get("data_type", TYPE_UINT16)
                byte_order: str = dp.get("byte_order", ORDER_BIG)
                scale: float = float(dp.get("scale", 1.0))
                offset: float = float(dp.get("offset", 0.0))
                count = _register_count(data_type)

                if reg_type == REG_INPUT:
                    response = await self._call_modbus(
                        "read_input_registers", slave_id, address=address, count=count
                    )
                else:
                    response = await self._call_modbus(
                        "read_holding_registers", slave_id, address=address, count=count
                    )

                if response.isError() or not getattr(response, "registers", None):
                    message = (
                        f"Modbus read error on {dp['name']} "
                        f"(unit {slave_id}, addr {address}): {response}"
                    )
                    if getattr(response, "exception_code", None) != ILLEGAL_DATA_ADDRESS:
                        raise UpdateFailed(message)

                    if dp_id not in self._invalid_addresses:
                        _LOGGER.warning("%s", message)
                        self._invalid_addresses.add(dp_id)
                    continue

                raw_value = _decode_registers(
                    list(response.registers[:count]), data_type, byte_order
                )
                results[dp_id] = round(raw_value * scale + offset, 6)
                self._invalid_addresses.discard(dp_id)

            return results

        except UpdateFailed:
            raise
        except Exception as err:
            self.client.close()
            raise UpdateFailed(f"Error communicating with Modbus device: {err}") from err

    async def async_write_datapoint(
        self, datapoint: dict[str, Any], target_value: float
    ) -> None:
        """Write a scaled user value back to a holding register."""
        reg_type: str = datapoint.get("register_type", REG_HOLDING)
        if reg_type != REG_HOLDING:
            raise HomeAssistantError(
                f"Datapoint '{datapoint['name']}' is not a holding register and cannot be written."
            )

        slave_id: int = datapoint[CONF_SLAVE_ID]
        address: int = int(datapoint["address"])
        data_type: str = datapoint.get("data_type", TYPE_UINT16)
        byte_order: str = datapoint.get("byte_order", ORDER_BIG)
        scale: float = float(datapoint.get("scale", 1.0))
        offset: float = float(datapoint.get("offset", 0.0))

        if scale == 0:
            raise HomeAssistantError("Scale factor must not be zero.")

        raw_target = (float(target_value) - offset) / scale
        if data_type != TYPE_FLOAT32:
            raw_target = round(raw_target)

        try:
            words = encode_registers(raw_target, data_type, byte_order)
            await self._ensure_connected()

            if len(words) == 1:
                response = await self._call_modbus(
                    "write_register", slave_id, address=address, value=words[0]
                )
            else:
                response = await self._call_modbus(
                    "write_registers", slave_id, address=address, values=words
                )

            if response.isError():
                raise HomeAssistantError(
                    f"Modbus write error on {datapoint['name']} "
                    f"(unit {slave_id}, addr {address}): {response}"
                )

            await self.async_request_refresh()

        except HomeAssistantError:
            raise
        except Exception as err:
            self.client.close()
            raise HomeAssistantError(
                f"Failed writing to {datapoint['name']} (unit {slave_id}, addr {address}): {err}"
            ) from err

    async def async_shutdown(self) -> None:
        """Close the Modbus connection."""
        self.client.close()
