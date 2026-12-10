# MOPPER 1.4.56 — meshLINK

USB/ESP-NOW standardmäßig kompatibel mit meshLINK Schritt 15. D1-Software bleibt unverändert.
115200 Baud, 8N1. ESP-NOW-Kanal gemäß D1-Firmware (1).

| Byte | Bedeutung |
|---|---|
| 0 | triggerID (MOPPER: 1–30) |
| 1 | functionID |
| 2 | val1 |
| 3–7 | val2–val6 |

- **FN70**: reserviert für MOPPER-Trigger auf Basis der vorliegenden FUNCTION_IDS.txt (in den dort aufgeführten Sketch-Versionen bisher frei). val1=0: in MOPPER konfiguriertes Fade; 1–255: optionaler Fade-Override. val2–6 derzeit 0/reserviert.
- Standardausgabe: z.B. ID 7 als CSV `7,70,0,0,0,0,0,0\n`. Für PWMrecvr und andere FN0-Empfänger: im Werkzeugfenster TRIGGER/Frequenzanalyse neben SENDEN auf FN 70 klicken, um global FN 0 einzustellen. Die gewählte Einstellung wird gespeichert, gilt auch für Timeline und automatische FFT-Trigger. Es wird jeweils **ein** Paket gesendet.
- Empfang: FN0, FN70, FN50–52 mit ID 1–30. FN0 und MIC verwenden konfiguriertes Fade; MIC-Bitmaske wird nicht als Fade interpretiert. Status, Konfiguration und Pegeldaten lösen keine Medien aus. Nullwert-Trigger aktivieren auch Shader mit voller Ereignisstärke.
- Acht geordnete Feldzeilen (LF/CRLF), vollständige uint8-Werte erforderlich. Fragmentierte USB-Reads werden zusammengesetzt; beschädigte/unvollständige Pakete verworfen.
- Kein MOPPER_PING im meshLINK-Modus. USB OK bedeutet Port konfiguriert/schreibbereit; TX-USB bedeutet Daten an serielles Betriebssysteminterface übergeben, keine Funkquittung. Empfang im Live-Modus; am D1 keine Info/Diagnose offen lassen (i/d pausieren USB-RX-Ausgabe).
- Portwahl wie bisher automatisch, explizit mit `--serial-port /dev/ttyUSB0`; F7 öffnet neu. Alte MOPPER-Bridge-Firmware bleibt über `--serial-protocol legacy` nutzbar (alter Heartbeat und TX-Befehl, kein FN70). Optional `--esp-function 0|70` für meshLINK beim Start.
- Tests: C++ Parser, Traffic, tatsächliche native Serial-Schleife am Pseudo-Terminal, Timeline-Routing und REMOTE-Preview-Client. Hardwaretest mit realem ESP8266 und GPU sowie vollständiger nativer Build bleiben notwendig.

Keine Änderung an Rendering, Mouse/Touch, REMOTE, Plugin-ABI oder Sessionformat.
