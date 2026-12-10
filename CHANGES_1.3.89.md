# MAPPER 1.3.89 BETA — lokale Tablet-Fernbedienung (erster Schritt)

- SYSTEM-Pie: **TABLET** startet / stoppt eine lokale Web-Fernbedienung.
- SYSTEM-Werkzeugfenster: **TABLET FERNBEDIENUNG** AN/AUS.
- Beim Start wird ein zeitlich auf die laufende Sitzung beschränkter zufälliger Zugangsschlüssel erzeugt; QR-Code und lokale URL erscheinen am Desktop.
- Browser im selben WLAN/Tablet-Hotspot: QUELLEN auswählen, Sichtbarkeit, generische BILDANPASSUNG (Helligkeit/Sättigung) und vorhandene Pluginparameter. Keine Physarum-Abhängigkeit.
- Änderungen werden im MAPPER-Hauptthread verarbeitet; keine Bildschirmkopie, kein Videostream, kein Renderthread-Webzugriff.
- Keine Internet-/Cloudabhängigkeit. Python3-Standardbibliothek als Webserver; lokal mitgelieferter BSD-lizenzierter QR-Generator. Anzeige per Tkinter, andernfalls SVG über `xdg-open`.
- Für Sicherheit: Remote ist standardmäßig AUS, zufälliger Pairing-Token, POST/GET API mit Bearer-Prüfung, nur lokale Loopback-Kommandos zum MAPPER-Prozess; jeder Befehl validiert Quellgruppe und Parameter.
- HTTP ohne TLS: nur in vertrautem WLAN/Hotspot verwenden, nicht im offenen Besucher-WLAN; kein Portforwarding.
- Dies ist ein erster Beta-Schritt, **noch keine** Touch-Kalibrierung des O-Menüs, Zeitleisteneditor oder vollständige Systemsteuerung vom Tablet.
- FULL/LITE behalten die bisherigen Plugin-, Physarum-, LFO- und O-Funktionen bei.

### Tests

- Separater C++-Test: lokaler Bridge-Prozess, Start/Stop, JSON-Escaping und Statusdatei.
- Python-Integrationstest: Web-Routen, fehlende/korrekte Autorisierung, Kommandoweitergabe, Pairing-Token-Löschung.
- Ein vollständiger SDL/GStreamer-Build und reale Mehrbeamer-Tests wurden in der Buildumgebung **nicht** durchgeführt.
