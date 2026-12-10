# MOPPER 1.4.70 – MOPPER HUB

## Nutzung
- Alle beteiligten MOPPER auf 1.4.70 aktualisieren; REMOTE auf jedem aktivieren.
- Eine beliebige Instanz wie bisher mit dem QR-Code koppeln; im Dropdown MOPPER HUB werden andere laufende Instanzen angezeigt. Avahi ist empfohlen. IPv4-Broadcast und die lokale Portsuche sind zusätzliche Erkennungspfade.
- Jede Zielinstanz einmal separat koppeln: QR-Link (mit Fragment) oder privaten 40-stelligen Kopplungscode in der Hub-Oberfläche eingeben. Auf der direkt gekoppelten Remote-Seite des Zielgerätes lässt sich der Code mit KOPPLUNGSCODE anzeigen/kopieren. Nicht öffentlich teilen.
- NAME benennt die ausgewählte Instanz. FPS und Erreichbarkeit erscheinen im Dropdown. Bekannte Offline-Geräte bleiben im Browser gespeichert.
- Ein Port-/IP-Wechsel einer Zielinstanz ist innerhalb desselben geöffneten Hub-Origins transparent. Das Hub-Lesezeichen muss allerdings selbst erreichbar bleiben; Browser-Speicher ist pro Host/Port getrennt. Es gibt keinen reservierten gemeinsamen mopper.local-Namen und keine automatische Umschaltung auf einen anderen Hub, wenn der Einstieg aus ist.
- Bei mehreren Prozessen auf demselben Rechner werden standardmäßig freie persistente Slots in Startreihenfolge belegt. Für zuverlässige Zuordnung unabhängig von Startreihenfolge optional `MOPPER_REMOTE_INSTANCE=2 ~/.local/share/mapper/run.sh` (analog Slot 1, 3 usw.). Erster Slot übernimmt die alte Kopplung.
- Die WebSocket-Verbindung zum Hub bleibt verfügbar; für gewählte entfernte Instanzen wird jeder Befehl über eine persistente HTTP-Verbindung zum Ziel weitergeleitet. Keine Gruppenaktionen; das bestehende Remote-Menü wirkt ausschließlich auf die ausgewählte Instanz.
- LAN-HTTP wie bisher: nur in vertrauenswürdigen Netzen nutzen; kein Internet-Portforwarding. Discovery gibt keine Schlüssel oder Projektdaten aus. WLAN-Client-Isolation kann auch automatische Erkennung verhindern.

## Tests
Echte lokale Mehrprozess-Tests für getrennte Authentifizierung, HTTP- und WebSocket-Befehle, Upload, Name und erneute Erkennung nach Portwechsel. JS-Harness für Auswahl und Kopplung; bestehende HTTP/WS-, Timeline- und Preview-Tests. Physische Raspberry-Pi-/WLAN- und Handy-UI-Tests stehen aus.
