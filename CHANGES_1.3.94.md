# MAPPER 1.3.94 BETA – REMOTE: Bewegung und Projektoren

- REMOTE: Joystick nur für Verschieben; ringförmiger Drehgriff ab 12 Uhr, separat rechts vertikaler Größenregler mit neutraler Mittelstellung. Alle Griffe springen beim Loslassen zurück; das Medium behält die neue Position, Drehung und Größe.
- Korrektur: Rotation/Skalierung von canvasMapped-Medien erfolgt jetzt unter Berücksichtigung der virtuellen Canvas-Pixelmaße. Verhindert rhombusförmige Verzeichnung auf Canvas mit ungleichem Seitenverhältnis (z.B. 6000x3000).
- REMOTE: 85-ms-Bewegungsschritte mit kleinerer Einzelschrittweite statt 110 ms, für feinere Bewegungen.
- REMOTE: O / PROJEKTOREN erhält Touchbearbeitung für unabhängige Canvas-Ausschnitte, vier Eckpunkte des Ausgabewarpings, Reset und Sperre. Manipuliert ausdrücklich nicht die SDL-/Ubuntu-Monitorpositionen.
- REMOTE: Bild-/Masken-/Luma-Regler ergänzt: invert, blurStrength, maskInset, maskRound, maskSoft, lumaMode, lumaThreshold, lumaSoftness.
- Behoben: doppelte Blur-Variablendeklaration im REMOTE-Zeitleistencode von 1.3.93.
- Die Webbedienung bleibt ohne Plugins und Internet nutzbar. Physarum/Blobtracker bleiben separate Plugins; QR und System-REMOTE sind unverändert.
- Sicherheitscheck: lokal eingeschalteter HTTP-Server mit Kopplungsschlüssel, gültige Bereichsprüfungen auf Python- UND C++-Seite; Vor-Ort-WLAN sollte vertrauenswürdig sein.

## Tests
C++ isoliert: Aspect-Rotation, Mirroring, Layer-Sperre, Projektor-Crop/Warp/Reset/Lock. Python/HTTP: Authentifizierung, Parameter- und geometrische Werteprüfungen. Chromium mobil 390 px: Ring/Größe/Snapback, O Touchausschnitt/-warp, Wischränder, keine horizontalen Überläufe. Node-JS-Syntax und Python py_compile.

## Noch nicht getestet
Vollständiger SDL/GStreamer-Build und reale Ubuntu-/Wayland-Installation mit angeschlossenen Beamern, Projektorzuordnung in realen Mehrbeameraufbauten. BLEIBT BETA. Die O-Fernkalibrierung vor einem Live-Einsatz zunächst mit einem Testbild ausprobieren.
