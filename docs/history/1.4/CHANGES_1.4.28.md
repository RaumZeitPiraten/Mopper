# 1.4.28 UNIVERSAL BETA
- Native ausklappbare ID-Spur über der Zeitleiste: Doppelklick, Marker ziehen, ID 1–30, Mülleimer, Lokal/ESP-NOW. Pro sourceGroup, in der Session gespeichert.
- Auslösung im RUN bei Vorwärts-Wiedergabe. Loop erneut, Pingpong rückwärts nicht. Keine Scrub-Auslösung. Direkte lokale Selbsttrigger derselben Videoquelle werden unterdrückt; absichtliche mehrstufige Ketten möglich.
- FFT: pro Marker Lokal/ESP-NOW, manueller Funkversand mit ID-Auswahl. Alte Sessions standardmäßig Lokal an, Funk aus.
- Serielle Bridge 115200 mit Handshake und begrenzter TX-Queue, kein automatisches Weiterleiten von RX.
- Separater D1-Sketch. Keine Änderung am öffentlichen Schlüssel, Universal-Update-Pfad oder Plugin-ABI.
- Tests: isolierte Timeline-Logik und FFT; vollständiger Build, SDL-Oberfläche, Pi, D1 und reale Loop/Pingpong-Grenzen noch nicht getestet. Bei großen Zeitsprüngen werden Marker vorsichtshalber übersprungen. Remote-Webinterface unverändert.
