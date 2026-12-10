# MOPPER 1.4.61 Universal Beta

- Oberstes Pizza-Segment auf 12 Uhr: aktueller Modus SIMPLE oder ADVANCED, mit Hinweis auf den jeweils anderen Modus. Anklicken schaltet sofort im selben Kontext um. In EDIT und RUN. Kein zusätzlicher Button außerhalb des Rings.
- Modus wird geräteweit gespeichert, getrennt von Sessions; bisherige Installationen starten ohne Einstellung in ADVANCED.
- SIMPLE: Hintergrund QUELLE, EBENEN (Auswahl auch verdeckter Medien), DISPLAYS, SYSTEM; Medien QUELLE, FX, LAYER, AUSGABE, SYSTEM, X. Keine WERKZEUGE, TRIGGER, MODUL, BLOB.
- QUELLE: BILD / VIDEO. FX: HELL/KONT inklusive Lichter, SÄTT, INVERT, BLEND, BLUR, FADE, LUMA. LAYER: WAHL, VORN, HINTEN, SCHLOSS, SICHTBAR, RESET, STANDBILD (nur bearbeitbares Video im EDIT). AUSGABE unverändert.
- SYSTEM: AUTOSTART, ABSCHALTEN, PROJEKT (Neu, Öffnen, Speichern, Speichern als), KONVERTIERUNG (Auto, 480p, 720p, Original), REMOTE. Bestätigungsdialoge und Shutdown-Timer unverändert.
- ADVANCED erhält alle bisherigen, kontextabhängigen Menüpunkte. SIMPLE blendet nur die sichtbaren Optionen aus, verändert keine vorhandenen Trigger, Effekte, Plugins oder Medien. Remote und Tastaturkürzel bleiben wie zuvor.
- Tests: Root-Kontexte, Hit-Test bei 12 Uhr, Moduswechsel in RUN/EDIT, Persistenz, Menüpunkte und Untermenü-Speicher. Native GUI/Layout auf Zielgerät noch prüfen (SDKs hier nicht vorhanden).
