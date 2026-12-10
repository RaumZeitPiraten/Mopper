# MOPPER 1.4.52 – Multi-output Preview Beta
- Alle aktiven Ausgänge entsprechend Monitorpositionen oder einzelner Ausgang. Gemeinsames Pixelbudget; einzelne Bilder nacheinander übertragen und im Browser zusammengesetzt. Keine synchronisierte Mehrmonitoraufnahme.
- Vollbild mit Browser-API und CSS-Fallback, Touch-Zoom/Pan.
- WS: längere Antwort-/Heartbeat-Zeitlimits, Browser-Log bei Abbruch. Keine Wiederholung unbestätigter Aktionen. Keine Garantie, dass tatsächliche WLAN-Abbrüche beseitigt sind.
- GPU-Readback zusätzlich per MapBufferRange, sofern GetBufferSubData fehlt. Nativer Build und GPU-/Handy-Test ausstehend.
- Ungewarpter Canvas, Einzelquellen-Preview und Zeichenwerkzeuge sind noch nicht enthalten.
- Tests: python3 tests/test_remote_preview.py, python3 tests/test_remote_websocket.py, node tests/test_realtime_client.js; JS-Syntax geprüft.
