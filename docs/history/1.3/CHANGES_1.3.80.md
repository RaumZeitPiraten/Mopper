# MAPPER 1.3.80 BETA – Werkzeugmenü und O-Ansicht

- Werkzeug-Reiter PHYSARUM: echte AN/AUS-Schalter für 0/1-Parameter; Maskenzeichnen, Startpunkte und ID-Edit im Werkzeugfenster. Weitere Pie-Funktionen angebunden.
- Pie-Menü benennt MODUL bei Physarum um und zeigt nur tatsächlich bestehende Tastenkürzel.
- O-Menü: Shift beim Drehen rastet auf 15° ein; ohne Shift stufenlos.
- O-Menü: eigenes rahmenloses Fenster mit X rechts oben; Ziehen/Skalieren über SDL-WM-Hit-Test (abhängig von Wayland/X11).
- O-Menü: immer frische physische Monitorgeometrie von SDL_GetDisplayBounds, zusätzlich klar getrennte gespeicherte Projektion-Ausschnitte. Ein Monitor pro Display auch bei alten/duplizierten Ausgabefenstern.
- Bestehende individuell eingestellte Projektionsausschnitte bleiben absichtlich erhalten; physische Monitore werden beim Neustart neu ausgelesen. A im O-Menü ordnet Projektionsausschnitte bei Bedarf entsprechend der aktuellen Geometrie neu an.
- Diagnose im O-Kopf: wie viele Displays SDL tatsächlich meldet. Wenn diese Zahl von den Ubuntu-Einstellungen abweicht, liegt es in der SDL-/Compositor-Erkennung, nicht an der Session.
- Kein privater Physarum-Code im MAPPER-Update. Nur BETA, Hardware-/Full-Build ausstehend.
