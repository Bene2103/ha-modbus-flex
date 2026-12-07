"""Constants for the Modbus Flex integration."""

from homeassistant.const import Platform

DOMAIN = "modbus_flex"
PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.NUMBER, Platform.SELECT]

CONF_SLAVE_ID = "slave_id"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_DATAPOINTS = "datapoints"

DEFAULT_PORT = 502
DEFAULT_SLAVE_ID = 1
DEFAULT_SCAN_INTERVAL = 10

REG_HOLDING = "holding"
REG_INPUT = "input"

ENTITY_TYPE_SENSOR = "sensor"
ENTITY_TYPE_NUMBER = "number"
ENTITY_TYPE_SELECT = "select"
ENTITY_TYPE_TEXT_SENSOR = "text_sensor"
SUPPORTED_ENTITY_TYPES = [
    ENTITY_TYPE_SENSOR,
    ENTITY_TYPE_NUMBER,
    ENTITY_TYPE_SELECT,
    ENTITY_TYPE_TEXT_SENSOR,
]
CONF_SELECT_OPTIONS = "select_options"

TYPE_UINT16 = "uint16"
TYPE_INT16 = "int16"
TYPE_UINT32 = "uint32"
TYPE_INT32 = "int32"
TYPE_FLOAT32 = "float32"

SUPPORTED_DATA_TYPES = [
    TYPE_UINT16,
    TYPE_INT16,
    TYPE_UINT32,
    TYPE_INT32,
    TYPE_FLOAT32,
]

ORDER_BIG = "big"
ORDER_LITTLE = "little"
ORDER_WORD_SWAP = "word_swap"
ORDER_LITTLE_WORD_SWAP = "little_word_swap"

SUPPORTED_BYTE_ORDERS = [
    ORDER_BIG,
    ORDER_LITTLE,
    ORDER_WORD_SWAP,
    ORDER_LITTLE_WORD_SWAP,
]
