# MOPPER 1.4.57 – ParaSights Multi-MOPPER
Implementiert Trigger-Routing nach dem Entwurf meshMOPPER v0.1. D1 meshLINK Schritt 15 unverändert.

Instanz n (1–10): eigene Ereignisse FN(70+2*(n−1)), gezielter Empfang FN(71+2*(n−1)).
Beispiel: MOPPER 1 TX70/RX71, MOPPER 2 TX72/RX73, MOPPER 3 TX74/RX75.

## Bedienung
1. Auf jedem Rechner SYSTEM → ESP-NOW / MOPPER öffnen und eine **eindeutige Instanznummer** auswählen. TX/RX werden angezeigt.
2. Global FN0 und MIC FN50–52 sind standardmäßig aktiviert; Empfang der geraden Event-FNs anderer MOPPER ist standardmäßig deaktiviert. Eigene Event-FN wird nie empfangen. Nur die eigene ungerade Ziel-FN wird unabhängig von den Filtern akzeptiert.
3. Standard TX: eigenes Event oder global FN0. Alte Einstellung aus 1.4.56 wird übernommen.
4. Timeline und FFT: je Marker LOKAL/ESP-NOW wie bisher, neu die Zielauswahl direkt daneben. Manuelle Trigger im TRIGGER-Tab ebenfalls mit Zielauswahl. STANDARD nutzt die gerätebezogene Einstellung; EIGENES EVENT die eigene gerade FN; GLOBAL FN0; MOPPER 1–10 die jeweilige ungerade Ziel-FN. Für lokalen Start auf dem eigenen Gerät LOKAL nutzen, nicht auf Funk-Loopback verlassen.
5. Instanz und Filter werden gerätebezogen in ~/.config/mapper/esp-routing (bzw. XDG_CONFIG_HOME) gespeichert; Ziel pro Marker in der Session. Alte Sessions bleiben lesbar. Bei einem Rollback auf alte Software gehen die Marker-Ziele beim erneuten Speichern verloren.
6. CLI optional --mopper-instance 1..10; --esp-function 0|70 bleibt als Auswahl global/eigenes Event (bei anderer Instanz entsprechend deren gerade FN). Legacy serial mode bleibt ohne Instanzadressierung.

## Protokoll
CSV acht Bytes unverändert. ID 7 an MOPPER 2: 7,73,0,0,0,0,0,0. Eigenes Event von MOPPER 2: 7,72,0,0,0,0,0,0. Gültige Trigger-ID 1–30. Bei FN70–89 gilt val1=0 für konfiguriertes Fade, 1–255 für Fade-Override. val2–6 derzeit reserviert.
ID 0 bleibt für spätere Steuer-/Statusbefehle reserviert; konkrete Befehle (Helligkeit, Pause, Session-Wechsel etc.) noch nicht implementiert.
Eingehende Trigger werden nicht unmittelbar wieder ausgesendet. Bewusst konfigurierte zyklische Timeline-Ketten können weiterhin Rückkopplungen verursachen. ESP-NOW Broadcast ist keine garantierte Zustellung; TX-USB ist keine Funkquittung.

## Migration
MOPPER 1.4.56 reagiert noch auf FN70; deshalb bei Multi-MOPPER alle Instanzen aktualisieren. Neue Geräte starten mit Instanz 1 – unterschiedliche Nummern manuell zuweisen. Die bereits vorhandenen anderen Mesh-Sketches müssen die reservierten FNs freihalten.

## Tests
Parser und 100 Instanzkombinationen; echte native serielle Schleife im Pseudo-Terminal; Konfiguration speichern/laden; alte/neue Session-Marker; Timeline EDIT/RUN, Live-Timeline, FFT, Traffic, Remote-Preview-Client. Vollständiger nativer GUI-Build und physischer D1-/Multi-Rechner-Test am Zielsystem erforderlich.
