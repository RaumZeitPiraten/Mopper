# MAPPER 1.3.84 BETA – Physarum AUTO-Format

- Physarum GPU/CPU: AUTO berechnet die gemeinsame Simulationsauflösung aus dem umschliessenden Bereich der genutzten aktiven Projektorausgänge (SDL-Geometrie), statt vier festen Presets.
- Unterschiedliche Auflösungen, Hochformat und Lücken werden berücksichtigt. Keine heimliche Herabskalierung. Pixel- und echte GL-Grenzen werden geprüft, bei Fehler bleibt bisherige Auflösung.
- AUTO/MANUELL ist pro Physarum-Simulation gespeichert; alte R-Sessions bleiben als MANUELL kompatibel.
- Änderungen der aktiven Monitoranordnung lösen AUTO-Neuberechnung aus; höchstens alle 1,5s und nur bei tatsächlicher Änderung.
- Das O-Menü bezeichnet Monitore nun als DISPLAYS, perspektivische Projektorkorrektur als BEAMER-WARP und Quellbearbeitung als QUELLEN. Bildschirmpositionen des Betriebssystems sind NICHT Fassadenkoordinaten.
- Bestehender Privater Physarum-Plugin-Code bleibt getrennt.

Bekannte Grenze: Die Simulation muss beim Formatwechsel neu gestartet werden. Hohe Auflösungen können die GPU/CPU stark belasten und temporär mehr VRAM benötigen. Ein vollständiger SDL/GStreamer-Build und ein Test mit drei Beamern sind noch ausstehend.
