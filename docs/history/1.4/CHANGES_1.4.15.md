# 1.4.15 BETA – Monitorskalierung

- Das native Werkzeugfenster berücksichtigt die GNOME-Monitorskalierung (z. B. 166 %) aus `~/.config/monitors.xml` auch unter SDL2/XWayland. SDL-DPI und ein vorsichtiger hochauflösender Laptop-Fallback decken weitere Konfigurationen ab. Ist SDL unter Wayland bereits in logischen Pixeln unterwegs, wird nicht doppelt skaliert.
- **Gesamte Bedienoberfläche** des Werkzeugfensters wird vergrößert: Fenstergröße, Schrift, Icons, Scrollbereich, Zeitleiste, Playhead, Klick-/Drag-Koordinaten, Scissor-Viewport sowie die rahmenlosen Fenster-Hit-Tests. Projektions- und Videoauflösung bleiben unverändert.
- Radialmenüs: Rendering einschließlich Schrift um den Menümittelpunkt skaliert; inverse Mausumrechnung, vollständig begrenzt auf den verfügbaren Monitor. Die bisherige Menügrößen-Einstellung bleibt als Feinabstimmung erhalten.
- Beim Verschieben des Werkzeugfensters auf einen anderen Bildschirm wird dessen Skalierung automatisch übernommen.
- Manuell: Strg + Mausrad oder Strg + Plus/Minus im Werkzeugfenster; Strg + 0 setzt die Automatik zurück. Persistenz unabhängig von MAPPER-Sessions in `~/.config/mapper/ui-scale`. Alternativ `MAPPER_UI_SCALE=1.66` als Start-Umgebungsvariable.
- Keine Änderung an Sessions, Shadern, Video-Decodern, Remote-UI und der Projektion.

## Teststatus

- C++-Unit-Tests für GNOME-Profile mit 166 %, Wayland-Doppelskalierung, mehrere Monitore und Mauskoordinaten.
- JS/Python- und vorherige Timeline-Seek-Regressionstests.
- Ein vollständiger MAPPER-C++-Build und ein realer SDL2/GNOME-Multimonitor-Praxistest sind auf der Zielhardware noch erforderlich.
