# MAPPER LITE 1.3.27 – Automatische Medienoptimierung (Pi 4)

**Testversion.** Video-Preroll/Looping und Kamera aus 1.3.26 wurden nicht verändert.

## Integrierte Bedienung

1. MAPPER über `bash install.sh` installieren und starten.
2. Ausgangs-Session wählen und ggf. Änderungen speichern.
3. Rechtsklick → **SYSTEM → MEDIEN → AUTO / 480P / 720P / ORIGINAL**.
4. Einmalig wird im Hintergrund konvertiert. Der Fortschritt steht in
   `~/.cache/mapper/media-optimizer.log`.
5. Nach Abschluss wechselt MAPPER automatisch in eine **neue** Session.
   Das ursprüngliche Projekt und die Originalvideos bleiben erhalten.

Während der Konvertierung bitte keine Mapping-Änderungen vornehmen. Das
Optimieren kann auf dem Raspberry Pi deutlich länger als die Filmlänge dauern;
es geschieht einmalig, nicht bei jedem Loop. Der Prozess läuft mit niedriger
Priorität. Bei einem Fehler bleibt die ursprüngliche Session aktiv.

## Auswahl in AUTO (Pi 4)

MAPPER schätzt die Darstellungsgröße der Layer aus den gespeicherten
Projektions-Quads und berücksichtigt die Anzahl **unterschiedlicher Videos**.

- 1 Video, groß/vollbild: **Original** (bis 1080p), sonst maximal 1080p.
- 1 Video, klein: bis 720p.
- 2 Videos: in großen Flächen bis 1080p, sonst bis 720p.
- 3–4 Videos: kleine Flächen bis 480p; große bis 720p.
- Ab 5 Videos: in der Regel bis 480p; für ausgesprochen große Flächen bis 720p.

AUTO ist eine **Vorbereitungsentscheidung**, kein live umschaltendes
Multiresolution-Streaming. Bei stark veränderter Layer-Anordnung bitte die
gewünschte Medienqualität erneut aus der Original-Session vorbereiten.

Bereits vorhandene 480p-Test-Proxies aus 1.3.26 werden nach Prüfung wiederverwendet.

Die Auflösung wird nie hochskaliert. Geeignete H.264-Videos werden nicht
unnötig neu kodiert. Die Framerate wird bei Neukodierung auf höchstens 25 FPS
begrenzt. Der Audiozweig wird bei den **neu erzeugten** Video-Proxies entfernt
(derzeit verwendet MAPPER ihn nicht zur Videoausgabe).

Auf Nicht-Pi-4-Hardware verwendet AUTO die Originale, um keine unnötigen
Qualitätsverluste zu riskieren. Manuell gewählte Profile funktionieren auch dort.

## Orte und Wiederverwendung

- Videocache: `~/.cache/mapper/media-proxies/{480p,720p,1080p}/`
- Vorbereitungslog: `~/.cache/mapper/media-optimizer.log`
- Abgeleitete Session: `~/.local/share/mapper/sessions/<NAME>-pi4-auto.mapper`
  (bzw. `-pi4-480p`, `-pi4-720p`, `-pi4-original`).
- Zuordnung Originalpfad↔Cache: `<NAME>.mapper.proxy.json` im Sessionordner.

Die Original-Session wird nie überschrieben. Existiert eine gleichnamige,
nicht von diesem Optimierer angelegte Session, wird der Vorgang abgebrochen.
Auch vorhandene Physarum-Plugins werden weder in den Cache noch auf einen
öffentlichen Server kopiert. Kamera- und Testquellen bleiben unangetastet.

## Besondere Hinweise

- Das `SYSTEM → MEDIEN`-Menü funktioniert nur bei normaler Session-Verwaltung,
  nicht mit `--state-file`.
- Für die Konvertierung werden `ffmpeg` und `ffprobe` gebraucht. Das
  Installationsskript berücksichtigt `ffmpeg` als Abhängigkeit.
- Früher erstellte `-pi4-480p-test`-Sessions werden beim Wechsel zu einem neuen
  Profil auf ihre Originalsession zurückgeführt (sofern diese vorhanden ist).
- Der Pi-4-Hardwaretest, ein vollständiger C++-Build sowie Langzeittests stehen
  noch aus. Vor produktiven Ausstellungen bitte erst ausprobieren.
