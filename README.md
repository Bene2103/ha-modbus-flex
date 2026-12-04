<p align="center">
  <img src="custom_components/modbus-flex/brand/logo.png" alt="Modbus Flex Logo" height="120" />
</p>

# Modbus Flex

Benutzerdefinierte Home-Assistant-Integration zum Einrichten von Modbus-TCP-Geräten und dynamischen Verwalten von Datenpunkten über die Weboberfläche. Diese Integration wurde mit Hilfe von KI erstellt.

## Funktionen

* **Einrichtung über Config Flow:** Host/IP, Port und Abfrageintervall direkt in Home Assistant konfigurieren.
* **Datenpunkte über Options Flow verwalten:** Datenpunkte hinzufügen, bearbeiten, löschen und das Abfrageintervall nachträglich anpassen.
* **Unit-ID pro Datenpunkt:** Ein Modbus-TCP-Gerät kann über dieselbe Verbindung Register mit unterschiedlichen Unit-IDs lesen und schreiben.
* **Sensor- und Number-Entitäten:**
  * `sensor` für Holding- und Input-Register (`uint16`, `int16`, `uint32`, `int32`, `float32`).
  * `number` für schreibbare Holding-Register inklusive Grenzwerten (`min_value`, `max_value`) und Schrittweite (`step`).
* **Byte- / Word-Order & Skalierung:** Unterstützung für `big`, `little`, `word_swap` und `little_word_swap` sowie linearem Skalierungsfaktor und Offset (`Rohwert * scale + offset` bzw. umgekehrt beim Schreiben).

## Installation

### Manuell

1. Kopiere den Inhalt von `custom_components/modbus-flex` nach `/config/custom_components/modbus_flex` in deiner Home-Assistant-Installation.
2. Starte Home Assistant neu.
3. Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **Modbus Flex**.

### HACS (Benutzerdefiniertes Repository)

1. Öffne in Home Assistant **HACS → Drei-Punkte-Menü → Benutzerdefinierte Repositories**.
2. Trage die URL deines GitHub-Repositories ein und wähle als Kategorie **Integration**.
3. Installiere **Modbus Flex** und starte Home Assistant neu.

## Datenpunkte verwalten

Öffne nach dem Anlegen des Geräts unter **Einstellungen → Geräte & Dienste → Modbus Flex** den Punkt **Konfigurieren**:

* **Datenpunkt hinzufügen:** Legt einen neuen Datenpunkt mit Modbus Unit-ID (Standard `1`), Registeradresse, Registertyp (`holding` / `input`), Entitätstyp (`sensor` / `number`), Datentyp, Byte-/Word-Reihenfolge, Skalierung, Offset und Einheit an.
* **Datenpunkt bearbeiten:** Passt bestehende Parameter an, ohne die interne ID des Datenpunkts zu verändern.
* **Datenpunkt löschen:** Entfernt einen Datenpunkt aus der Konfiguration.
* **Intervall anpassen:** Ändert das Polling-Intervall in Sekunden.

Beim Aktualisieren übernehmen vorhandene Datenpunkte automatisch die bisherige Unit-ID ihrer Verbindung. Du kannst sie anschließend einzeln bearbeiten.

### Datenpunkte im Dashboard verwalten

Die Karte listet die Modbus-Datenpunkte pro Gerät mit Unit-ID, Registeradresse, Registertyp, Entitätstyp, Datentyp und Einheit. Datenpunkte lassen sich in der Tabelle hinzufügen, bearbeiten und löschen. Die Verwaltung ist Home-Assistant-Administratoren vorbehalten.

1. Starte Home Assistant nach der Installation der Integration neu.
2. Öffne **Einstellungen → Dashboards → Ressourcen** und füge `/modbus_flex/modbus-flex-card.js` als **JavaScript-Modul** hinzu. Falls der Menüpunkt fehlt, aktiviere den erweiterten Modus in deinem Profil. Bei YAML-verwalteten Ressourcen trägst du dieselbe URL mit `type: module` ein.
3. Öffne dein Dashboard im Bearbeitungsmodus und füge eine **manuelle Karte** mit diesem YAML hinzu.

```yaml
type: custom:modbus-flex-card
title: Modbus-Datenpunkte
```

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
