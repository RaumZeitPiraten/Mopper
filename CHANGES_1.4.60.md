# MOPPER 1.4.60 Universal Beta

Remote-Kürzel (TASTATUR AN/AUS oben in der Bedienleiste):
- E = EDIT/RUN; Leertaste = ALL PAUSE; X = GRID; Tab/Shift+Tab = nächste/vorige Quelle; V = Sichtbarkeit der gewählten Quelle.
- 1–4 = Ecke wählen; Pfeile = 1 Pixel, Shift+Pfeile = 10 Pixel (Canvas-Pixel bei Canvas-Quellen, Ausgabepixel bei älteren Quellen); R = Geometrie der aktuellen Quelle zurücksetzen. Gesperrte Quellen bleiben geschützt. Strg+Z / Strg+Shift+Z = Mapping Undo/Redo, im Malmodus native Masken-Undo/Redo; Strg+S = speichern.
- O/L/P führen zu Remote PROJEKTOREN/ZEITLEISTE/PARAMETER; H öffnet Remote-Tastenhilfe. F schaltet Vollbild des Ziel-Projektors; F9/F10/F11 bei explizit gewähltem Projektor verändern dessen Viewport. Weitere vorhandene Plugin-/Desktop-Kürzel (u. a. K, T, M, S, F7) verwenden native Logik. Nicht alle Browser geben alle Funktionstasten frei.
- Es wird nur eine begrenzte Menge diskreter MOPPER-Befehle übertragen, niemals OS-Tastatureingabe. Formulare, Browser-/Systemkombinationen (außer den ausdrücklich gewählten MOPPER-Kürzeln) werden nicht abgefangen. ESC, Fensterfokusverlust und Offline deaktivieren Tastatur und verwerfen ausstehende, noch nicht gesendete Befehle. Kein Remote-Dateidialog, Programmbeenden oder Shift+R-Massenreset; Trigger-Haltetasten wählen die ID, ohne eine Position am lokalen Mauszeiger zu setzen.
- Keine Änderung am Funkprotokoll, der Projektstruktur oder der Remote-Netzwerkadressierung.
- Tests: native Dispatch-Funktion mit Stubs, Client-Ereignistests, HTTP/WS-Authentifizierung und Befehlsgleichheit, Timeline/Preview/Import/Reset Regressionen. Vollständigen GUI-Build und physischen Browser/Tastatur/Pi vor Ort prüfen.
