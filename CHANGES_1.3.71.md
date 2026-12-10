# MAPPER 1.3.71 BETA – Blur, Zeitleisten-Griffe, Pie-Menü, Marken

Aufbauend auf 1.3.70. Sessions, Plugin-ABI und Dateiformate unverändert.

## Blur
- **Sauberer Weichzeichner** für Video, Bild, Kamera und Fenster: Der Shader
  tastet eine passend grobe Mipmap-Stufe ab (17 Punkte). Keine verschobenen
  Doppelbilder mehr; der größte Radius ist etwa dreimal so groß (120 statt 41
  Quellpixel). Mipmaps werden nur erzeugt, solange eine Ebene wirklich unscharf
  ist, und je Bild höchstens einmal pro Ebene.
- Shader-/Plugin-Quellen (z. B. Physarum) behalten den bisherigen Blur, weil
  ihre Texturen dem Plugin gehören.
- Rückfall: `MAPPER_BLUR=classic` schaltet überall auf den alten Blur zurück.

## Zeitleiste
- Blur-Griffe sind blaue **Tropfen**; der Blur-Bereich ist ein Keil, der vom
  Clip-Rand zum Tropfen ausläuft.
- Fade-Griffe sind kleine **Rampen** (Einblenden steigt an, Ausblenden fällt ab).
- Greifzonen und Bedienung unverändert.

## Werkzeugfenster
- Heißt jetzt **WERKZEUGE** (Fenstertitel und Pie-Eintrag).
- **Geänderte Bereiche sind markiert:** Titel getönt, Akzentpunkt und
  Kurzfassung rechts, auch eingeklappt – z. B. `FX • ADD · LUMA SCHWARZ`,
  `ZEITLEISTE • TRIM · FADE · BLUR`, `TRIGGER • MIC · ESP`,
  `SYSTEM / START • AUTOSTART · TIMER 45 MIN`.

## Pie-Menü
- **WERKZEUGE** steht bei jedem Rechtsklick direkt im Menü: auf einer Quelle
  (statt ZEITLEISTE) und auf dem Hintergrund (statt EBENEN – die Quellenliste
  im Werkzeugfenster wählt ebenfalls alle, auch verdeckte Quellen). Die
  Ebenen-Auswahl bleibt im Code und in den Zuweisungs-Menüs erhalten.
- **Mitte auf oberster Ebene:** Play-Symbol statt Text, weil der Klick das Menü
  schließt und in den RUN-Modus wechselt (im RUN-Modus: Stift für EDIT).
  Darunter klein, worauf geklickt wurde; Hinweiszeile beim Überfahren.

## Ebenen-Griffe im Bild
- **Masken-Griff** als runde Marke mit „Rahmen im Rahmen“-Symbol; beim
  Überfahren steht die Bedienung daneben, beim Ziehen Rand/Rundung/Weiche in %.
- **Vollformat-Schalter** sitzt jetzt fest knapp innerhalb der oberen rechten
  Ecke, spiegelbildlich zum Masken-Griff unten rechts; Symbol zeigt nach innen,
  wenn die Ebene bereits im Vollformat ist. Hinweistext mit Umlauten.

## Zeiger
- Der Systemzeiger ist aus, sobald MAPPER selbst ein Fadenkreuz oder einen
  Pfeil zeichnet. Ohne eigenen Zeiger (z. B. über dem Parameter-Panel) erscheint
  er im EDIT-Modus wie bisher.

## Wirklich getestet
- `build.sh --full` und `--lite` auf Ubuntu 24.04 x86-64, aus den entpackten
  Quellarchiven; keine neuen `-Wall`-Warnungen.
- Unter Xvfb mit Software-OpenGL bedient und Bildschirmfotos geprüft: neuer
  Blur gegen alten (Standbild, Maximalwert), Tropfen/Rampen, Marken an
  ZEITLEISTE und FX, Pie-Mitte, WERKZEUGE aus beiden Pie-Menüs, Masken-Marke
  mit Hinweis, Vollformat-Schalter.

## Nicht getestet
- Blur auf laufendem **Video** (hier kein H.264-Decoder) und auf Pi 4/5:
  Mipmap-Erzeugung pro Bild kostet GPU-Zeit; auf dem Pi bitte Bildrate prüfen.
- Zeiger-Verhalten auf echtem Desktop (Screenshots zeigen den Systemzeiger nicht).
- Ziehen des Masken-Griffs (Prozentanzeige), mehrere Beamer, Wayland.
