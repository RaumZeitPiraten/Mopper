# MAPPER 1.3.92 BETA – REMOTE Zeitleiste und Quellenreihenfolge

- Im Browser neue ZEITLEISTE: Auswahl der Quelle, Pause/Weiter, Pingpong, Sichtbarkeit, Live-Playhead, Trim Start/Ende und Fade In/Out.
- Quellen im Browser mit Pfeilen in der echten Projektionsreihenfolge verschieben (zOrder wie Werkzeugfenster).
- Trim/Fade nur bei Medien mit bekannter Videodauer; keine erdachte Dauer für Shader, Kameras und Standbilder.
- Bei gespiegelt ausgegebenen Medien werden die Sessionwerte gemeinsam aktualisiert.
- Der Browser benötigt keine Plugins und überträgt keine Videobilder.
- Netzwerksicherheit: Kopplungsschlüssel unverändert, neue HTTP-Befehle mit Whitelist und nativer Wertevalidierung.
- O-Menü, Physarum, LFO, Remote-QR und bestehendes Sessionformat unverändert.

Beta: Integration in vollständigen SDL/GStreamer-Desktop-Build muss auf Ubuntu getestet werden.
