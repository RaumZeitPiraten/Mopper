# MOPPER 1.4.37 Universal

- EDIT: Jede editierbare Quelle erhält einen dauerhaft sichtbaren, neutralen
  1-Pixel-Rahmen mit dunkler Kontrastunterlage.
- Rahmen unabhängig von Sichtbarkeit, Fade, Triggerzustand und Videotextur.
- Auch gemeinsam genutzte Canvas-Quellen auf anderen Ausgabefenstern.
- Ausgewählte Quelle weiterhin farbig und mit Eckgriffen, Rahmen zuletzt
  gezeichnet. Keine Änderung an Medienwiedergabe, Triggern oder RUN.
- Projektordner, Remote-Warteschlange und FPS-Limit aus 1.4.36 unverändert.

Tests: native Overlay-Funktion mit aufgezeichneten GL-Aufrufen (unsichtbare
und ausgefadete Medien, fehlende Textur, externe Quelle, Auswahl, RUN);
native Timeline-ID-Routing. Vollständiger Build und visueller Pi-Test
in dieser Umgebung nicht möglich (SDL/GStreamer-Entwicklungsbibliotheken fehlen).
