# MAPPER 1.3.30 BETA — Sichtbarer Konvertierungsfortschritt

SYSTEM > KONVERTIERUNG zeigt nach der Bestätigung eine fortlaufende
Fortschrittsanzeige im Editor / im Uebersichtsfenster an. Sie zeigt den
Gesamtfortschritt in Prozent und die aktuell bearbeitete Datei; auch bereits
vorbereitete Cache-Dateien werden berücksichtigt. Die Anzeigen werden nur im
Bedienfenster eingeblendet und nicht auf gesonderten Projektorausgaengen.

Der Fortschritt stammt aus FFmpegs `-progress`-Protokoll; er wird beim ersten
Cache-Treffer sofort vorangeschoben. Die Session wird nach dem abgeschlossenen
Vorbereitungslauf weiterhin automatisch gewechselt. Es ist kein manueller
Neustart nötig.

Der Erfolg bezieht sich auf die Vorbereitung der Session. Wie bisher können
nicht-lesbare Einzeldateien mit Warnung beim Original verbleiben; die Details
stehen in `~/.cache/mapper/media-optimizer.log`.

Unveraendert: GStreamer Videostart/Loop, I420/OpenGL, Shader, Bilder, Kameras,
Plugin-Verwaltung, Rechtsklick-Auswahl. FULL bleibt bei seiner vorherigen
Decoder-Pipeline. Keine privaten Plugins im öffentlichen Paket.
