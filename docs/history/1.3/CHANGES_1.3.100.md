# MAPPER 1.3.100 BETA – Build-Hotfix

- Fix: `pm_set_autostart()` wird vor der ersten Verwendung in `remote_command()` deklariert. Dadurch wird der Compilerfehler aus 1.3.99 behoben.
- Fix: Rückgabewert des Kamera-Warndialogs wird erfasst; kein `-Wunused-result` mehr an dieser Stelle.
- Funktionen von 1.3.99 bleiben unverändert: REMOTE MIC-Meter, Autostart, Shutdown-Timer, projektorweise weiche Kantenmaske.
- Die Tests unter Ubuntu mit realem Projektor sind weiterhin erforderlich.
