# MOPPER 1.4.58 Universal Beta

- Remote / Zeitleiste: ID-Spur statt doppeltem Fortschrittsbalken. ID am Playhead hinzufügen, Marker antippen, verschieben oder löschen; ID 1–30, LOKAL, ESP-NOW, Standard-/Global-/MOPPER-Ziel. Dieselben Marker und Sessions wie im Desktop-Werkzeug, auch bei Live-Quellen.
- Browser animiert den Playhead zwischen echten Positionsmeldungen; bei Stillstand oder ausbleibendem Status stoppt die Interpolation. Marker blitzen bei Auslösung auf. HIDE entfernt; PAUSE und PINGPONG unter der Timeline.
- Globale FPS in der Titelzeile, unabhängig vom ausgewählten Tab.
- Remote / Quellen: KONVERT UPDATE wendet das aktive Profil AUTO, 480p oder 720p auch auf neu hinzugefügte Clips an. Bestätigung vor dem Vorgang, Statusanzeige. ORIGINAL ist nicht konvertierbar. Der Vorgang kann die Wiedergabe unterbrechen und in eine neue abgeleitete Session wechseln. Vorhandene Originale und alte Sessions bleiben erhalten. Vorhandene passende Proxys werden wiederverwendet.
- HTTP und WebSocket unterstützen dieselben validierten Marker- und Konvertierungsaktionen.
- Tests: C++-Markerparser, JavaScript-Client-Harness, HTTP/WS-Importtests und echte FFmpeg-Testclips. Native GUI/GPU und realer Browser vor Ort testen; in der Entwicklungsumgebung fehlen native SDKs und die Chromium-Binärdatei.
