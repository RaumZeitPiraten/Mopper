# MAPPER 1.3.76 BETA – Blobtracker Qualität und privater Online-Pluginbereich

Basis: 1.3.75 FULL/LITE. Physarum-Engine und der normale Medienweg bleiben unverändert.

- Blobtracker-FX: Ausgabequalität als direkt sichtbare drei Schalter SCHNELL / NORMAL / FEIN unter FX, sobald Blobtracker auf dem selektierten Video/Kamera aktiv ist. Auch im BLOBTRACKER-Dropdown; im Pie-Menü BLOB > QUALITÄT als Ring-Slider. Alle nutzen das bestehende Layer-Feld `blobQuality`, `render-quality` und den bisherigen Sessionwert. Keine zusätzlichen Bildkopien.
- SYSTEM > PLUGINS: zusätzlich ONLINE LADEN neben LOKALES ZIP. Plugindialog unterstützt HTTPS-Download aus passwortgeschütztem Serverordner mit Basic Auth, ohne Passwortspeicherung. Lokale Prüfung/Installation bleibt unverändert.
- Beigefügtes PHP-Indexskript für den Pluginserver wird separat und **nicht** als Teil des öffentlichen MAPPER-Updateverzeichnisses geliefert.
- Keine automatische Plugin-Updatelogik, keine Verbindung im normalen Renderloop.

Nur gezielte statische und isolierte Tests durchgeführt; vollständiger SDL/GStreamer-Build sowie Ubuntu- und Raspberry-Pi-Test stehen aus.
