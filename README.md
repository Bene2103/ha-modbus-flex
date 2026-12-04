<p align="center">
  <img src="custom_components/modbus-flex/brand/logo.png" alt="Modbus Flex Logo" height="120" />
</p>

# Modbus Flex

Benutzerdefinierte Home-Assistant-Integration zum Einrichten von Modbus-TCP-Geräten und dynamischen Verwalten von Datenpunkten über die Weboberfläche. Diese Integration wurde mit Hilfe von KI erstellt.

## Funktionen

* **Einrichtung über Config Flow:** Host/IP, Port, Slave/Unit-ID sowie Abfrageintervall direkt in Home Assistant konfigurieren.
* **Datenpunkte über Options Flow verwalten:** Datenpunkte hinzufügen, bearbeiten, löschen und das Abfrageintervall nachträglich anpassen.
* **Sensor- und Number-Entitäten:**
  * `sensor` für Holding- und Input-Register (`uint16`, `int16`, `uint32`, `int32`, `float32`).
  * `number` für schreibbare Holding-Register inklusive Grenzwerten (`min_value`, `max_value`) und Schrittweite (`step`).
* **Byte- / Word-Order & Skalierung:** Unterstützung für `big`, `little`, `word_swap` und `little_word_swap` sowie linearem Skalierungsfaktor und Offset (`Rohwert * scale + offset` bzw. umgekehrt beim Schreiben).

## Installation

### Manuell

1. Kopiere den Ordner `custom_components/modbus_flex` in das `custom_components`-Verzeichnis deiner Home-Assistant-Installation (`/config/custom_components/modbus_flex`).
2. Starte Home Assistant neu.
3. Gehe zu **Einstellungen → Geräte & Dienste → Integration hinzufügen** und suche nach **Modbus Flex**.

### HACS (Benutzerdefiniertes Repository)

1. Öffne in Home Assistant **HACS → Drei-Punkte-Menü → Benutzerdefinierte Repositories**.
2. Trage die URL deines GitHub-Repositories ein und wähle als Kategorie **Integration**.
3. Installiere **Modbus Flex** und starte Home Assistant neu.

## Datenpunkte verwalten

Öffne nach dem Anlegen des Geräts unter **Einstellungen → Geräte & Dienste → Modbus Flex** den Punkt **Konfigurieren**:

* **Datenpunkt hinzufügen:** Legt einen neuen Datenpunkt mit Adresse, Registertyp (`holding` / `input`), Entitätstyp (`sensor` / `number`), Datentyp, Byte-/Word-Reihenfolge, Skalierung, Offset und Einheit an.
* **Datenpunkt bearbeiten:** Passt bestehende Parameter an, ohne die interne ID des Datenpunkts zu verändern.
* **Datenpunkt löschen:** Entfernt einen Datenpunkt aus der Konfiguration.
* **Intervall anpassen:** Ändert das Polling-Intervall in Sekunden.

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).
