# MAPPER 1.4.1 BETA – Physarum GPU Diagnose

- Pluginliste nennt Physarum jetzt **Physarum GPU** statt CPU/GPU.
- Pluginquelle wird nur dann als vollständig installiert angeboten, wenn CFG **und** die benötigte Bibliothek hinter dem Release-Symlink vorhanden sind.
- Falls die Installation nur in der Versionsdatenbank steht, erscheint der Zustand **Installation unvollständig** statt einer falschen Erfolgsmeldung.
- Ist das Plugin installiert, scheitert aber `pm_create`/GPU-Initialisierung, zeigt MAPPER nun einen präzisen Hinweis auf `~/.local/share/mapper/physarum-runtime.log`.
- Kein Rückfall auf ein anderes Physarum-Backend bei einem Startfehler.
- Dies ist eine Diagnosekorrektur im Hauptprogramm; sie kann einen tatsächlich fehlschlagenden EGL/GPU-Start nicht automatisch reparieren.
- BETA: Echter Build und GPU-Start innerhalb von MAPPER auf Raspberry Pi 5 müssen geprüft werden.
