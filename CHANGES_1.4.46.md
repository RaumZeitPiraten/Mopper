# MOPPER 1.4.46 Universal Beta

- QUELLEN: ALLE AUS wechselt zu ALLE AN, wenn keine Quelle sichtbar ist. Quellenstatus bleibt maßgeblich; bei gemischtem Zustand ALLE AUS. Nur gelistete Quellgruppen betroffen.
- LICHTER (0–3): neutral 0, helligkeitsgewichtete RGB-Verstärkung, Schatten bis 15% Luminanz unverändert, sanfter Übergang bis 65%. Begrenzung auf maximalen RGB-Kanal schützt Farbverhältnisse. Keine zusätzlichen Texturzugriffe/Renderpasses. Session, Kopien, Parameter-Reset, Remote, Werkzeugfenster und Helligkeits-Pie unterstützt. HELLIGKEIT bleibt unverändert: positive Werte Gamma-Anhebung, negative lineare Abdunkelung. Andere FX können Schatten weiterhin ändern.
- Remote BEWEGUNG: TASCHENLAMPE mit vorhandener Cursorgröße, eigener Zielprojektor-Auswahl bei mehreren Ausgängen, unabhängig von Quelle/Lock, auch im RUN. Joystick steuert Licht statt Medium; kein Betriebssystem-Mauszeiger; bei Stillstand nach 850 ms unsichtbar. FEIN entfernt, beim Aktivieren SCHNELL, beim Ausschalten NORMAL. Ein Lichtpunkt pro Instanz. Kein Internet nötig.
- RUN: Systemcursor wird bei SDL Mouse-Enter explizit ausgeblendet. Für labwc/Wayland, falls ein Compositor-Cursor ohne Maus sichtbar bleibt, optionales Hilfsprogramm. Ohne Eingriff in die Desktop-Einstellungen durch das Update selbst. Auf dem Pi einmalig als Desktop-Benutzer:

```sh
sudo apt install wtype
python3 ~/.local/share/mapper/current/tools/setup_labwc_cursor.py
```

Danach grafische Sitzung neu starten. Das Hilfsprogramm ergänzt eine HideCursor-Tastenbindung (Alt+Super+H) in der vorhandenen labwc-Konfiguration, legt bei Änderungen eine Sicherung an und setzt eine lokale MOPPER-Markierung. MOPPER ruft wtype bei Vollbildstart auf, wenn die Markierung vorhanden ist und labwc läuft. Zum Deaktivieren: gleicher Python-Befehl mit `--disable`. Die Tastenbindung bleibt dabei erhalten. Bei bereits anders belegter Tastenkombination wird nicht überschrieben. Keine Garantie für abweichende labwc-Versionen oder Compositoren.

Tests: HTTP-Befehle, Reset-Gruppen, GLSL mit Mesa, Timeline und Video-Padding. Vollständiger nativer Build nicht möglich (fehlende SDL/GStreamer/GL-Entwicklungsbibliotheken); praktischer Trixie- und Remote-GUI-Test erforderlich. Keine Änderungen an der Videodekodierung.
