# MAPPER LITE 1.3.25 – Raspberry Pi 4, Loop-Fix-Beta

Behebt den fehlenden EOS-Event bei Videos ohne Audiospur. In 1.3.24
wurde stets `audioQueue ! fakesink` angelegt, obwohl es z. B. in
`6-optimiert.mp4` keine Audio-Pads gibt. GStreamer sammelt EOS-Meldungen
aller Sinks und konnte darum den gesamten Stream nicht beenden.

## Änderungen

- Dateivideos: Nur der Videozweig wird beim Start angelegt. Jede tatsächlich
  auftretende Audiospur/zusätzliche Spur erhält dynamisch einen fakesink.
- Default-Loops (ohne Trim/Pingpong) springen mit `gst_element_seek_simple`
  nach 0; angepasste Segmente behalten `gst_element_seek`.
- Log: `[Video-Loop] EOS empfangen, Durchlauf N` (die ersten drei Durchläufe,
  danach jeder hundertste). Seek-Fehler werden ausdrücklich angezeigt.
- Die Startlogik aus 1.3.24 mit Preroll und vollständigem Neuaufbau bleibt.
- FULL 1.3.22, private Physarum-Plugins, Kamera, I420, GL unverändert.

## Installieren

Vorher MAPPER schließen. ZIP entpacken und im Ordner `MAPPER_v1.3.25_LITE`
`bash install.sh` ausführen. Erzeugt das neue Release `1.3.25-lite` und
setzt den Symlink `current`, ohne ältere Releases oder Sessions zu löschen.

## Test

1. Mit `nureins` und `6-optimiert.mp4` 1–2 Minuten laufen lassen.
2. Kontrollieren, dass `[Video-Loop] EOS empfangen, Durchlauf 1`, 2 und 3
   erscheinen und sich das Bild tatsächlich wiederholt.
3. Danach `6.mp4` mit Audio und mehrere Layer zusammen testen.
4. Falls kein Loop: gesamte Konsole/Log und ggf. `Seek fehlgeschlagen` sichern.

Optionales `TEST_VIDEO_PIPELINE_PI4.sh` prueft per `playbin` nur, ob das
Video in GStreamer dekodierbar ist; es testet nicht MAPPERs eigene Pipeline.

Hinweis: Quellcodepaket; kein Kompilier-/Hardwaretest in dieser Umgebung.
