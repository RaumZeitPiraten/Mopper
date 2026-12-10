# MAPPER 1.3.59 BETA – globale Zeitleiste

- Ein einziges SDL-Werkzeugfenster mit Timeline; kein neuer Projektionsausgang und kein zweiter Videodecoder.
- Zeitleiste per System-Titelleiste frei zwischen Monitoren verschiebbar und während EDIT/RUN sichtbar.
- Linksklick auf ein anderes Medium bzw. Layer-Auswahl im Pie aktualisiert das Fenster automatisch.
- Live-Playhead aus dem GStreamer-Positionscache, mit Zeitangabe in Sekunden.
- Pingpong direkt unter Trim-, Fade- und Loop-Pausen-Einstellungen umschaltbar.
- Pingpong-Richtung bleibt bei einer automatischen Loop-Pause erhalten.
- Wenn die ausgewählte Ebene gelöscht wird, bleibt die Zeitleiste für eine neue Auswahl geöffnet.
- L öffnet/schließt das Fenster, PLAY > ZEITLEISTE öffnet/wählt das aktuelle Medium.

Hinweis: Rückwärts-Wiedergabe setzt Decoder-Unterstützung voraus; Hardwaredecoder auf älteren Raspberry Pis können dies einschränken. Öffnen/Schließen der Zeitleiste verändert nicht die Mediengeometrie.
