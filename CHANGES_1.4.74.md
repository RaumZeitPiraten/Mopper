# MOPPER 1.4.74 – Video-Transport / ALL PAUSE

- ALL PAUSE pausiert die vorhandenen Datei-Videos. Lokale und Remote-PLAY/PAUSE-Buttons können einen einzelnen Decoder (alle Mapping-Kopien) unabhängig davon wieder freigeben. Die übrigen Quellen behalten ihre Pause. Das globale Symbol zeigt an, ob noch global gesperrte Quellen vorhanden sind.
- RESUME ALL löst nur die durch ALL PAUSE entstandenen Pausen; vorbestehende Einzelpausen und Trigger-Bereitschaft bleiben erhalten.
- Beim tatsächlichen Wechsel EDIT → RUN werden sämtliche manuellen Video-Pausen und Mapping-Standbilder aufgehoben. Die normale Trigger-Präsentationslogik, bewusstes HIDE und automatische Loop-Pausen bleiben erhalten. Pause/Play im laufenden RUN-Modus bleibt bedienbar.
- Eigene Pause-Zeitbasis je Layer: Trigger-Uhr, Fades, Timeline und Loop-Deadline laufen nicht während einer manuellen Pause weiter. Die ID-only-Trigger-Verarbeitung aus 1.4.73 bleibt erhalten; ein laufendes oder pausiertes getriggertes Video lässt sich nicht durch erneute Trigger starten.
- Transportflags werden nicht in Sessions gespeichert. Beim Verteilen auf einen weiteren Ausgang übernimmt eine Decoder-Kopie ihre Pause-Flags.
- Tests: test_video_pause_routing.py (echte extrahierte C++-Transportfunktionen, simulierte Decoder), test_video_id_only.py, test_timeline_edit_routing.py, test_timeline_seek.py, test_remote_section_resets.py, test_video_replacement.py, test_remote_keyboard.py, test_live_timeline.py, test_remote_edit_cursor.py, test_remote_timeline_client.js. Nativer Gesamt-Build und Hardware-Test erforderlich.
