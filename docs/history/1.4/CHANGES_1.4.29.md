# MOPPER 1.4.29 UNIVERSAL BETA
- ID-Spur direkt oberhalb des Playheads, Markersteuerung darueber. Dateiname in geschlossener QUELLEN-Leiste; Zeitangabe oben rechts. Offene ID-Spur 26 px niedriger.
- Timeline-ID-Ereignisse bei getriggerten Videos verwenden die gleiche Laufzeit wie die sichtbare Timeline statt des ggf. veralteten Decoder-Positionscaches. Log [Timeline-ID], [ESP-TX]. Lokale und Funk-Routen bleiben unabhaengig, Sessionformat unveraendert.
- Standbild-Vorschau wird bei einem echten Medien-Trigger verlassen. RUN-Modus, Vorwaertswiedergabe; Scrubbing sendet nicht.
- D1 DUAL RX FIX4 bleibt unveraendert.
- C++-Unit-Tests fuer Timeline und FFT, Scrub-Test mit Stubs; kein vollstaendiger SDL/GStreamer-Build oder Hardwaretest in dieser Umgebung.
