# MAPPER 1.3.70 BETA – Oberfläche überarbeitet

Reine Darstellungs-Version auf Basis von 1.3.69 (lokale Pluginverwaltung
unverändert übernommen). Sessions, Dateiformate, Plugin-ABI, Trefferflächen
der Zeitleiste und alle Bedienwege bleiben unverändert.

## Neu

- **Echte, geglättete UI-Schrift** (IBM Plex Sans Condensed Medium, liegt unter
  `fonts/`, Lizenz OFL in `fonts/OFL.txt`) statt Strich- und Blockschrift:
  Werkzeugfenster, Pie-Menü, Hilfe, HUD und Übersicht nutzen dieselbe Schrift.
  Umlaute werden korrekt gezeigt (HINZUFÜGEN, SÄTTIGUNG, ÖFFNEN …), Dateinamen
  in ihrer echten Schreibweise.
- **Kein neues Systempaket:** Der Renderer ist `stb_truetype.h` (Public Domain)
  im Quellordner. Fehlt die Schriftdatei, zeichnet MAPPER automatisch wie bisher
  mit der Strichschrift. `MAPPER_UI_FONT=legacy` erzwingt die alte Schrift,
  `MAPPER_UI_FONT=/pfad/schrift.ttf` wählt eine andere.
- **Ein Thema für alles** (`pm_ui_theme.h`): Farben, Zeilenhöhen und geglättete
  Grundformen an einer Stelle. Abgerundete Flächen, Kreise und Pie-Segmente
  haben jetzt weiche Kanten ohne MSAA.
- **Werkzeugfenster:** Reiter als Text mit Akzentlinie, ruhige Akkordeon-Titel
  mit Pfeil links, Schalter ohne Statuspunkt (aktiv = Fläche + feiner Rand),
  Hover-Rückmeldung auf allen Elementen, Pfeilzeiger statt Fadenkreuz.
- **Regler kompakter** (38 statt 47 px je Zeile): Name links, Wert rechts,
  Spur darunter. Zweiseitige Regler (Sättigung) füllen ab der Null-Marke.
  Abschalt-Timer zeigt „45 MIN“ / „1 H 30 MIN“ / „AUS“.
- **Quellenliste:** Status als kleine Marke (HIDE rot, Trigger/Pause bernstein,
  LOOP gedämpft), aktive Quelle als Akzentfläche.
- **Zeitleiste:** Die helle Fläche im Clip ist die tatsächliche Deckkraft-Kurve
  (Fade-In steigt, Fade-Out fällt). Position/Länge oben rechts, Start- und
  Endzeit unter der Spur, Loop-Pause als zusammenhängender Dreifach-Schalter,
  Zufallspause zeigt den Bereich Min–Max. Griffe, Farben (Fade weiß oben,
  Trim weiß mittig, Blur blau unten) und Greifzonen wie bisher.
- **Pie-Menü:** Segmente mit feiner Fuge statt Trennlinien, weicher Schatten,
  überfahrenes Segment tritt hervor, eingeschaltete Einstellungen in dunklem
  Türkis mit hellem Außenrand (statt Blau), Hinweistext auf dunkler Plakette.
- **Panels im Hauptfenster** (MODUL PARAMETER, PRESETS, PILZ BILDLOOK) und die
  Beenden-Abfrage in derselben Formensprache: weiche Karte mit Haarlinie,
  runde Reglerknöpfe, LADEN/SICHERN als Umschalter, gespeicherte Slots mit
  Akzentpunkt. Position, Größe und Trefferflächen unverändert.
- `build.sh` meldet die Version jetzt aus `VERSION` (vorher fest eingetragen).

## Geänderte / neue Dateien (FULL und LITE identisch)

`pimapper-modular.cpp`, `build.sh`, `VERSION`, neu: `pm_ui_theme.h`,
`pm_ui_font.h`, `stb_truetype.h`, `fonts/IBMPlexSansCondensed-Medium.ttf`,
`fonts/OFL.txt`, `CHANGES_1.3.70.md`.

## Wirklich getestet

- Kompiliert auf Ubuntu 24.04 x86-64 mit `bash build.sh --full` (g++ 13, -O2)
  und zusätzlich mit `-Wall`: keine neuen Warnungen gegenüber 1.3.69.
- Gestartet unter Xvfb mit Software-OpenGL (Mesa llvmpipe); per Maus/Tastatur
  bedient und Bildschirmfotos geprüft: beide Reiter, alle Gruppen, Regler
  ziehen, ESP-IDs, Fade/Trim/Blur-Griffe, Loop-Pause, Quellenliste mit zwei
  Quellen, Modul-Parameter (Demo-Shader), Pie-Hauptmenü, Untermenü,
  Ringregler, Hilfe, Übersicht, Parameter-/Preset-/Bildlook-Panel,
  Beenden-Abfrage, sowie der Rückfall `MAPPER_UI_FONT=legacy`.

## Nicht getestet

- Raspberry Pi 4/5 (ARM64, V3D-Treiber), echte GPU-Treiber (Intel/NVIDIA),
  Wayland, mehrere Beamer/GL-Kontexte gleichzeitig, Blobtracker-Build.
- ESP-ID-Ringauswahl, Abschalt-Timer-Ring, Wiedergabe-Ring und Mal-/Masken-
  Werkzeuge: nutzen die neue Schrift und geglättete Bögen, wurden aber nicht
  einzeln gesichtet; ihre Farben sind noch die bisherigen.
- Physarum-Plugin mit der neuen Oberfläche (Parameter-Panel mit vielen Seiten).
- Die vier Manifeste müssen noch mit dem privaten Offline-Schlüssel signiert
  werden; ohne `.sig` lehnt der Updater das Paket ab.
