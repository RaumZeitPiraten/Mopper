# MAPPER 1.3.85 BETA – Plugin-LFO-Grundlage

- Zwei unabhängig einstellbare Sinus-LFOs mit 4–300 Sekunden Periodendauer.
- Die Plugin-Konfiguration entscheidet mit `modulate <parameter>`, welche Regler modulierbar sind.
- Im kontextabhängigen Plugin-Reiter pro Regler `AUS | 1 | 2` und bei aktiviertem LFO ein Bereichsregler mit zwei Griffen.
- Der normale Basiswert bleibt unverändert; ein Marker zeigt den laufenden Effektwert.
- LFO-Zeitbasis unabhängig von Simulations-FPS (SDL-Wanduhr).
- Session-Format bleibt v19, `U`-Records speichern die LFO-Auswahl und Grenzen; vorhandene `P`-Records speichern Basiswerte und die beiden Perioden.
- LFOs werden beim Modul-Auflösungswechsel beibehalten; keine neue Grafik-Pipeline oder Bildpuffer.
- Für das private Plugin wird v1.0.5 benötigt; öffentliche MAPPER-Archive enthalten keinen privaten Plugin-Quellcode.

**Teststand:** Eigenständiges LFO-C++-Modul und beide privaten Physarum-Engines kompiliert. Vollständiger MAPPER-Build mangels SDL2-/GStreamer-Entwicklungsdateien in dieser Umgebung nicht ausgeführt.
