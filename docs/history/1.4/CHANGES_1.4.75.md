# MOPPER 1.4.75 Universal Beta

- Entfernt die drei Schaltflächen für den bisherigen Loop-Pausenmodus. Zwei Griffe für Pause danach (0–120 s), zwei für Startverzögerung (0–5 s). Neue Quellen starten mit 0–0 s in beiden Bereichen. Schritte 0,1 s. Beide Regler unter der Videozeitleiste (Werkzeuge und Remote).
- 0–0 schaltet den Zeitbereich aus, identische Werte ergeben eine feste Dauer, sonst Zufall. Alte Sessions werden beim Laden migriert: AUS -> 0/0, FEST -> min/min, ZUFALL -> min/max. Neues optionales N-Feldpaar; alte Sessions bleiben lesbar.
- Datei-Videos: Trigger -> Startverzögerung -> Wiedergabe -> Pause danach -> Bereitschaft. Weitere Trigger während dieser Zeit werden nicht vorgemerkt. Der normale Loop-Pausenpfad bleibt erhalten. EDIT-Vorschau wird nach der Sperrzeit wieder freigegeben; RUN wartet auf den nächsten Trigger. Ausgangskopien eines Decoders teilen die Zeitbasis.
- Globale und manuelle Pause halten die Wartezeit an. Remote-Zeitleistenreset setzt beide Regler zurück. Das 8-Byte-Mesh-Protokoll und ID-only-Empfang bleiben unverändert.

## Prüfung
C++-Teilauszüge mit Decoder-Stubs, Sessionmigration und Roundtrip, Remote-Client-Logik (Node), echte HTTP-/WebSocket-Loopback-Anfragen und bestehende Pause-, Timeline-, Reset-, Austauschtests erfolgreich. Vollständiger nativer Build nicht möglich (fehlende SDL-/GStreamer-/GL-Entwicklungsbibliotheken); echte Projektionsausgabe und Touch-Bedienung noch auf Zielsystem prüfen.
