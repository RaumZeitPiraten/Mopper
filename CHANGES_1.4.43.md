# MOPPER 1.4.43 – Canvas-Ausschnitt-Reset
- O/AUSSCHNITT: separater AUSSCHNITT RESET direkt rechts im Projektorbereich, an derselben Stelle wie WARP RESET im Warp-Modus.
- Setzt nur den ausgewählten aktiven, entsperrten Projektor auf die automatische Standardanordnung gemäß SDL-Monitorpositionen und deren physischem Seitenverhältnis. Setzt die Ausschnittrotation auf 0, erfasst Undo und speichert die Session. Andere Projektoren, Medienpositionen, Warp und Soft-Edge bleiben unberührt.
- Remote/PROJEKTOREN: Reset-Button ist modusabhängig (AUSSCHNITT RESET / WARP RESET); Backend verwendet dieselbe native Reset-Funktion und prüft Sperre/Ausgang. Alte Warp-API bleibt kompatibel. Browser übernimmt den vom Rechner gemeldeten Ausschnitt.
- C++-Logik (native Funktion mit SDL-Stubs), authentifizierter HTTP/UDP-Befehlsweg, Remote-Switch und Importqueue sowie JS-/Python-Syntax geprüft. Vollbuild/GUI-Test wegen fehlender SDL-/GStreamer-Entwicklungsbibliotheken nicht ausgeführt.
