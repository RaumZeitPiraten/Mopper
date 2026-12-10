# MOPPER 1.4.45 Universal Beta

- Remote: Bereichsreset am Ende von Zeitleiste, Bewegung und Parameter. Nur die gewählte logische Quelle und deren Kopien werden geändert. Zeitleiste: voller Clip, Fade/zeitlicher Blur aus, Pingpong aus; laufende Videos starten das volle Segment neu. Pause, Sichtbarkeit, Trigger und ID-Marker bleiben erhalten. Bewegung: zentrierte, unverzerrte Ausgangsgröße (42% der Canvas-Breite, höhenbegrenzt), Spiegelung aus; gesperrte Quellen bleiben geschützt. Parameter: Bild-/Masken-/Luma-Werte und angebotene Plugin-Regler inklusive LFO-Zuweisung auf Standardwerte.
- Leertaste schaltet die globale Videopause um (auch bei Werkzeugfenster-Fokus); keine Wiederholung bei gehaltenem Tastendruck.
- Quellen: einzeilige abgeschnittene Namen ohne Zusatztyp; generierte Proxy-Hashes nicht im Anzeigenamen. Remote ALLE AUS als einzelner authentifizierter Gruppenbefehl. Bewusst versteckte Quellen werden nicht durch normale MIC/ESP-Trigger oder Loop-Pausen wieder eingeblendet. Einzelnes AN bleibt möglich.
- Snapping: nach dem Einrasten werden alle lokalen Rahmen aus der synchronisierten Canvas-Geometrie aktualisiert.
- Werkzeugfenster: Zeichnen/Swap höchstens ca. 20 FPS im Leerlauf, ca. 30 FPS beim Ziehen; eigener Systemzeiger statt mitgerendertem Cursor. Projektions-FPS und Decoder unverändert. Tatsächlicher Performancegewinn noch nicht auf Pi/Ubuntu gemessen.

## Tests
HTTP-/UDP-Remote-Kommandos (inklusive ungültiger Resets), C++-Logiktests für Bereichsreset, Gruppen, Locks und Rahmen-Synchronisierung mit Stubs, bestehende Canvas-, Rahmen-, Timeline- und Video-Meta-Tests sowie JS/Python-Syntax erfolgreich. Vollständiger nativer Build nicht möglich: SDL2-/GStreamer-/OpenGL-Entwicklungsabhängigkeiten fehlen in der Build-Umgebung. GUI, echte GPU-Performance und Hardwareverhalten auf Zielsystem prüfen.
