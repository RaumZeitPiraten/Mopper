# MAPPER 1.3.48 – experimenteller Zwischenstand

**Implementiert (Quellcode, noch nicht auf Zielhardware kompiliert):**
- Blob-Modi: 0 Canny-Kanten, 1 äußere helle Flächen, 2 hellste zusammenhängende Fläche (nach Durchschnittshelligkeit).
- Onion-Skin: Historiendauer 0–5 Sekunden, DECAY 0–100, DICHTE 1–30.
- FREEZE: Umschaltbar; Kontur-Historie wird bei `layer_trigger_play` zurückgesetzt.
- Neue Pie-Regler und Speicherung der Blobwerte in der Session unter einer neuen optionalen T-Zeile. Alte Sessions bleiben lesbar.
- Neue Filter erhalten die zuletzt eingestellten Blobwerte sofort beim Start.

**Noch nicht implementiert:**
- Unabhängige Einstellungen pro Blobtracker-Layer (aktuell global pro laufendem MAPPER).
- Gleichzeitiger Zugriff einer Original-Kameraquelle und eines Blobtrackers auf dasselbe physische V4L2-Gerät (weiterhin zwei getrennte Capture-Pipelines).
- Echte subpixel-dünne Linien; Mindestwert bleibt 1 Pixel.
- Trigger-Ereignisse aus sämtlichen MIC-Switch-Pfaden sind noch nicht in den FREEZE-Reset integriert.
- Die neue Filter-Implementierung konnte mangels SDL/GStreamer/OpenCV-Entwicklungsbibliotheken hier noch nicht kompiliert und getestet werden.

**Sicherheitshinweis:** Alle bisherigen Versionen bleiben erhalten. Dieses experimentelle Paket zuerst auf einem Testrechner verwenden. Keine proprietären Physarum-Dateien enthalten.
