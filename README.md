<p align="center">
  <img src="custom_components/modbus-flex/brand/logo.png" alt="Modbus Flex logo" height="120" />
</p>

# Modbus Flex

Modbus Flex is a custom Home Assistant integration for connecting Modbus TCP devices and managing their data points in the Home Assistant interface. The integration was built with the help of AI.

## Features

- Configure the host or IP address, port, and polling interval in Home Assistant.
- Add, edit, or delete data points and change the polling interval after setup.
- Set a Modbus unit ID per data point to read and write registers across multiple unit IDs over one TCP connection.
- Create sensor entities for holding and input registers. Supported data types are `uint16`, `int16`, `uint32`, `int32`, and `float32`.
- Create writable number entities for holding registers with a minimum, maximum, and step size.
- Create select entities that map raw holding-register values to named options.
- Display raw holding or input register values as named states in read-only text sensors.
- Set the byte and word order to `big`, `little`, `word_swap`, or `little_word_swap`. Modbus Flex applies `raw_value * scale + offset` when reading and reverses the calculation when writing.

## Installation

### Manual installation

1. Copy the contents of `custom_components/modbus-flex` to `/config/custom_components/modbus_flex` in your Home Assistant installation.
2. Restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and search for **Modbus Flex**.

### HACS custom repository

1. In Home Assistant, open **HACS → three-dot menu → Custom repositories**.
2. Add [Bene2103/ha-modbus-flex](https://github.com/Bene2103/ha-modbus-flex) and select **Integration** as the category.
3. Install **Modbus Flex** and restart Home Assistant.

## Manage data points

After adding the device, go to **Settings → Devices & services → Modbus Flex** and select **Configure** for the relevant entry.

The configuration dialogs and dashboard card follow your Home Assistant language preference. German and English are available.

- **Add data point** to set the unit ID (default `1`), register address and type, entity type, data type, byte and word order, scale, offset, and unit.
- **Edit data point** to change its settings while keeping its internal ID.
- **Delete data point** to remove it from the configuration.
- **Change polling interval** to set the time between polls in seconds.

When upgrading from a version that used one unit ID per connection, existing data points inherit that unit ID. You can then change it for each data point.

Sensors and writable numbers support an optional device class and icon. Search for an icon in the picker when adding or editing a data point. Sensors can also have a state class. For example, a temperature sensor can use the **Temperature** device class, the unit `°C`, the **Measurement** state class, and the `mdi:thermometer` icon.

For a register that uses fixed modes, choose **Text sensor** to display the active mode or **Select** to let users change it. Text sensors support holding and input registers. Select entities require a holding register.

Add a name for each raw value. For example, use `0` for **Off** and `0xD4` for **Auto** if your device's register list defines those values. Both entity types require an integer data type, scale `1`, offset `0`, and an empty unit. A value without a matching option appears as unknown in Home Assistant. The structured option editor in the integration requires Home Assistant 2025.7 or later. Earlier versions accept one `value = name` pair per line.

### Manage data points from the dashboard

The card lists data points by device and shows the current value, unit ID, register address and type, entity type, data type, and configured unit. The current value updates as the entity changes in Home Assistant and uses its display units. Home Assistant administrators can add, edit, and delete data points directly from the card.

Click a data column heading to sort the table. Click it again to reverse the order. The current value column updates its order as readings change and keeps missing readings at the bottom.

Click **Export CSV** to download the selected device's data points in their current order, including the values shown in the card and the settings needed to import them. The UTF-8 CSV opens in Excel. The German interface uses semicolons as separators and the English interface uses commas.

Click **Import CSV** and select a Modbus Flex export. Choose an existing device to append data points and skip identical entries, or choose **Create a new device** and enter its name, host, port, and polling interval. The whole file is validated before saving. The current value column is for reference and is ignored during import. For files exported before the configuration column was added, missing settings use the standard defaults. Export again to keep settings such as scaling and named options. Select entities and text sensors require their named options.

1. Restart Home Assistant after installing or updating Modbus Flex.
2. Go to **Settings → Dashboards → three-dot menu → Resources** and add `/modbus_flex/modbus-flex-card.js` as a **JavaScript module**. If Resources is hidden, enable **Advanced Mode** in your profile. For YAML-managed resources, use the same URL with `type: module`.
3. Reload the dashboard in your browser. Open the dashboard editor and add a **Manual** card with this configuration.

```yaml
type: custom:modbus-flex-card
title: Modbus data points
```

If Home Assistant reports **Custom element doesn't exist**, open `/modbus_flex/modbus-flex-card.js` on your Home Assistant address in a new browser tab. If the browser displays or downloads the JavaScript, check that the resource type is **JavaScript module** and reload the dashboard. If it returns **404**, check the installed Modbus Flex version and restart Home Assistant. If the **404** persists, check the Home Assistant logs for a `modbus_flex` setup error.

## License

Copyright (c) 2026.

Modbus Flex is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE.md). Commercial use requires separate permission from the copyright holder. This license covers the integration's own code and documentation. Third-party materials are subject to their own terms.

Earlier versions distributed under the MIT License remain available under those terms.
