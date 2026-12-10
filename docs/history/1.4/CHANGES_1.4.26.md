# MOPPER 1.4.26 – lokale Entwicklungsbeta

- TRIGGER im nativen Werkzeugfenster: MIC FFT global ein/aus, logarithmisches Spektrum 20 Hz–20 kHz, Peak-Hold, 48 kHz, 4096 Samples, Hop 1024; keine weitere Audio-Bibliothek.
- Doppelklick ins Spektrum legt Marker an; Kopf ziehen ändert Frequenz/Schwelle, seitliche Griffe ändern Bandbreite. ID-Dropdown 1–30, mehrere Marker pro ID möglich. Mülleimer oben mittig: Kopf darauf ziehen und loslassen. Aktive Marker, Cooldown und TEST pro Marker. Speicherung in Session (FFT/FFT_MARK).
- FFT sendet dieselben IDs wie das bisherige ESP-Routing (val1=0, normale Fade-Einstellung); Zuordnung im bestehenden ESP-ID-Menü. Keine separate FFT-ID-Maske. Pegel in dBFS (keine automatische Normalisierung). Während Marker-Drag kein automatisches Ereignis für diesen Marker.
- Testbild: 60 zufällige Sprüche, kein direktes Wiederholen, ein Spruch für alle Ausgänge, by RaumZeitPiraten bleibt. Kalibriergeometrie unverändert.
- Native Desktop-Oberfläche; Remote-Konfiguration nicht enthalten. Zoom und getrennte MIC-FFT/ESP-Zuweisung nicht enthalten.
- Tests: isolierte C++-FFT (1-kHz-Sinus, Frequenztrennung, Stille, Hysterese, Cooldown) und Tab-Layout erfolgreich. Hauptprogramm-Build nicht durchgeführt: SDL/GStreamer-Entwicklungspakete fehlen in Testumgebung. Hardware, native UI und Session-Roundtrip nicht getestet.
- Nicht signiert, kein Online-Update. Lokal über build.sh oder install.sh testen. Vor Verwendung vorhandene Sessions sichern. Keine privaten Schlüssel enthalten.
