# MOPPER 1.4.34 Universal / Depth FX 0.2.0 Beta

- FX-Pizzamenü enthält DEPTH FX für unterstützte Medien, wenn das optionale Plugin installiert ist. Öffnet den Depth-Bereich der Werkzeuge, ohne den Effekt automatisch einzuschalten.
- Neue Darstellungsart FLÄCHE: zusammenhängende texturierte Mesh-Fläche mit Tiefenprüfung. PUNKTE und bisherige Darstellungen bleiben erhalten.
- Qualitätsstufen AUTO / 480 / 720 / 1080 (maximale längste Kante, höchstens die tatsächliche Quellauflösung). AUTO: bis 480 auf ARM, 960 auf Desktop. Tiefenglättung unabhängig von RGB-Details. CPU-Bearbeitung mit adaptivem Zeitintervall. Tiefenglättung und Qualität werden pro Quellgruppe gespeichert.
- Optionales KI-Setup: KI-Button bei fehlendem Modell oder KI INSTALLIEREN öffnet einen Dialog mit dem Terminalbefehl, Kopieren und direkter Installation nach Bestätigung. Keine automatischen sudo-Aufrufe. Hintergrundprozess, Installationslog unter ~/.local/share/mapper/depth-ai/install.log (bzw. XDG_DATA_HOME). Bei fehlenden Systemvoraussetzungen siehe Plugin-Anleitung.
- Werkzeugfenster: sichtbarer Griff und Größenänderung auch in FFT; manuelle Höhe bleibt bei Inhaltswechseln erhalten. Wayland bzw. fehlende native Hit-Tests: normale Fensterdekoration als Fallback.
- ABI 1 bleibt erhalten, Qualitätsfunktion ist optional. Bestehende Pluginpakete/Sessiondateien bleiben lesbar. Für den vollen neuen Funktionsumfang sowohl MOPPER als auch das Depth-Plugin aktualisieren.
- Helligkeitsmodus erzeugt ein Relief und misst keine Entfernungen. KI liefert relative Tiefe; Modell und Laufzeit separat. Nicht mit einer Tiefenkamera gleichzusetzen.

## Prüfungen
Native Renderer-, ABI-/IPC-, Setup- und Fenster-Geometrietests; keine echte Webcam, kein realer KI-Modelltest und kein Raspberry-Pi-Performance-/Fenstermanager-Test in dieser Umgebung. Vollständiger App-Build benötigt SDL2-, OpenGL- und GStreamer-Entwicklungspakete.
