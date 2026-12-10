# MAPPER 1.3.36 DEV: Plugin-Katalog / Zugriff

- QUELLE > PLUGIN > KATALOG öffnet denselben Katalog wie SYSTEM > PLUGIN > KATALOG.
- QUELLE > PLUGIN > INSTALLIERT öffnet die bisherige lokale Presetauswahl.
- Physarum ist sichtbar und als geschützt gekennzeichnet. Der vorhandene signierte **lokale** Installer bleibt unverändert.
- Blobtracker ist im Katalog standardmäßig öffentlich markiert. Button „Blobtracker-Zugriff“ ermöglicht, den vorgesehenen Schutz pro Installation einzustellen.
- **WICHTIG:** Die Schlossmarkierung sowie die lokale Umschaltung sind nur der Verwaltungszustand, KEINE durchgesetzte Passwort- oder Download-Sicherung. Weder ein Passwort-Backend noch eine Serververteilung ist in dieser DEV-Version implementiert.
- Es werden weder Physarum-Dateien noch Zugangsdaten zum öffentlichen Server übertragen.
- Für echte geschützte Downloads braucht es einen HTTPS-Authentifizierungsdienst mit serverseitiger Zugriffskontrolle und signierten Paketen. Ein lokaler Schalter darf nicht als Downloadberechtigung gelten.
- Bestehende Versionen und Sessions vor Installation sichern. Dieses Paket ist ein Teststand und kein signiertes Update.
