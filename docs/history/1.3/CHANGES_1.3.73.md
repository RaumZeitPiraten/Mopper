# 1.3.73 BETA

- Pie-Ring BLUR / FADE: animierter, gelber Playhead basierend auf vorhandener Decoderposition; keine neue Videoabfrage.
- Effektphasen als radial verjuengte Keile, wie im UI-Mockup.
- Nach erfolgreich installiertem Update bietet der Updater „Jetzt neu starten“ oder „Spaeter“ an. Bei Zustimmung sendet er SIGUSR2 nur an den identifizierten laufenden MAPPER-Prozess; MAPPER beendet sich geordnet, speichert die Session, und startet die aktuelle Version ueber den stabilen Launcher.
- GNOME-Wartecursor: StartupNotify=false in neuen Desktop-Eintraegen; bestehende MAPPER-Eintraege werden beim Start einmalig korrigiert. SDL-Systemcursor wird explizit initialisiert.
- Doppelter Eck-Klick: Nur ev.clicks==2 schaltet den Modus; Klick 3 startet sofort das freie Verzerren statt erneut zu proportionalem Skalieren zu wechseln.
- Werkzeugfenster: Standardbreite von 730 auf 520 Pixel reduziert; bestehendes proportional-dynamisches Button- und Zeitleistenlayout bleibt frei skalierbar.
- Keine Aenderung an Plugin-Schnittstelle, Sessionformat oder Videopipeline.

**Tests:** isolierte C++-UI- und Geometrietests, Python-Updater-Tests, Signaturpruefung. Vollstaendiger Build mangels SDL-/GStreamer-Entwicklungsheaders hier nicht moeglich.
