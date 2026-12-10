# MAPPER 1.3.74 BETA – Blobtracker FX als eigenstaendiges Plugin

- Von 1.3.73, FULL und LITE.
- Videodatei/USB-Kamera/CSI-Kamera: FX > BLOBTRACKER an/aus, ohne zusaetzlichen Kamera-Decoder.
- Der Effekt wird im GStreamer-Pfad vor dem OpenGL-Upload verarbeitet (RGBA).
- Installation kompiliert IMMER den C++-Code aus der gewaehlten lokalen ZIP.
- Multi-Beamer-Kopien derselben Mediengruppe teilen einen gefilterten Decoder.
- Die Einstellungen und FX-Aktivierung werden mit der Session gespeichert (B/Z Datensaetze).
- Analyseauflösung und maximale Analyse-FPS sind einstellbar; v0.4 ist dafuer vorgesehen.
- Bestehende camera:blob-Quellen funktionieren weiter.
- Standbilder, GPU-Shader und Fensterquellen noch nicht im generischen FX-Pfad.
- Die Anwendung konnte hier mangels SDL/GStreamer/OpenCV-Headers NICHT vollstaendig gebaut werden.
