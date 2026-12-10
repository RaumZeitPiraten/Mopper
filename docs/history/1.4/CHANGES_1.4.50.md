# MOPPER 1.4.50 – Remote WebSocket (Phase 1)

- Persistenter WebSocket `/api/ws` am vorhandenen Remote-Port, gleiche Kopplung wie HTTP. Alle `/api/action`-Befehle nutzen denselben serverseitigen Validator und lokalen UDP-Dispatcher. Statusabfragen und Uploads bleiben HTTP; kein Bildstream in dieser Version.
- Im Remote-Kopf steht `VERBUNDEN · WS` oder `VERBUNDEN · HTTP`. Bei nicht verfügbarem WS bleibt die bestehende Steuerung erreichbar. Bei Verbindungsabbruch werden gesendete, nicht bestätigte Befehle nicht wiederholt. ACK bedeutet Weiterleitung an den lokalen UDP-Port, nicht bereits gerendertes Bild.
- Joystick, Drehung, Größenänderung und Taschenlampe: Zielintervall 20 ms bei WS, 40 ms mit HTTP; bei niedriger gemeldeter Projektions-FPS längeres Intervall. Bestehende Bewegungsraten bleiben zeitbezogen, nicht pauschal verdoppelt. Die tatsächlich erreichbare Rate hängt von Browser, Netzwerk und Projektionslast ab.
- Wiederverbindung mit Backoff, Heartbeat, Sitzungsprüfung, Origin-Prüfung, maximal acht WS-Sitzungen, maximal 2048 Byte je Nachricht, Rate-Limit, begrenzte Client-Warteschlange und ACK-Timeout. Hintergrundseite schließt WS und stellt die Verbindung beim Zurückkehren wieder her. Bereits beim nativen Prozess angekommene Befehle können nicht zurückgenommen werden; bestehender UDP-Bridge/Renderer unverändert.
- Mitgeliefert: wsproto 1.3.2 und h11 0.16.0 (BSD-Lizenzen, siehe `remote/vendor`). Keine zusätzliche Paketinstallation für aktuelle Python-3.10+-Systeme. Falls die Bibliothek nicht importierbar ist, bleibt HTTP verfügbar.
- Wie bisher ist der lokale HTTP- und WS-Verkehr nicht TLS-verschlüsselt; nur vertrauenswürdige lokale Netzwerke nutzen, keine Portweiterleitung aus dem Internet. mDNS-Verhalten des Android-Hotspots unverändert.
- Nächste getrennte Schritte: 1.4.51 adaptive Live-Vorschau, 1.4.52 Zeichen- und Plugin-Schnittstelle. Keine Änderung an SDL-, GPU-, Video- oder Plugin-Code in 1.4.50.

## Tests

`python3 tests/test_remote_websocket.py`: echte lokale Serververbindung, HTTP-Parität, falscher Schlüssel/falsche Origin, Grenzen, fragmentierte Nachrichten, Ping, 100 Bewegungsbefehle mit 50 Hz, erneute Verbindung. ACK ist nur die lokale Weiterleitung.

`node tests/test_realtime_client.js`: simulierte Browserverbindung, ACKs, Rückfall, Timeout, Wiederverbindung ohne Replay und Puffergrenzen.

Vorhandene Tests: Remote Discovery, Upload, UI, Licht, Abschnittsreset, Import-Warteschlange, Quellenmenü und Videoaustausch erfolgreich (native Teiltests mit Stubs).

Optional: `python3 tests/test_remote_websocket_browser.py` mit Chromium und Playwright. In der Release-Umgebung durch Chromium-Administratorrichtlinie (lokale URL blockiert) nicht ausführbar. Vollständiger nativer Build mangels SDL/GStreamer-Entwicklungsbibliotheken nicht ausgeführt. Pi/Android- und WLAN-Latenztests ausstehend.
