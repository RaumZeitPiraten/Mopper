# Gemeinsamer Quellcode für weitere Plattformen

Der gemeinsame Quellbaum bleibt die Quelle für alle Builds. MOPPERs
Sessionformat, logische Quellen-IDs und ABI in `module_api.h` sind
die Schnittstellen, die bei weiteren Portierungen erhalten bleiben
sollen. Die macOS-Erweiterungen liegen im Darwin-Zweig der
Build-Skripte, im Objective-C++-Modul und in Plattformzweigen
der C++-Hauptanwendung.

## Wartbare Plattformgrenzen

Gemeinsam bleiben Mapping, Sessionlogik, UI, Medienpipeline und
Plugin-Verträge. Plattformabhängig sind die Abfrage des Programmpfads,
Hardwarekameras, Desktop-Capture, serielle Geräte, Systemintegration,
Dialoge und das Laden dynamischer Bibliotheken. Bei Erweiterungen
zuerst diese Grenzen in kleine Adapter überführen und die bestehende
Linux- und macOS-Funktion je Adapter prüfen.

## Nächste Plattformschritte

| Ziel | Nächster zu prüfender Meilenstein |
| --- | --- |
| Linux x86-64 | Vollständiger Build aus dem gemeinsamen Quellbaum und Vergleich gegen das öffentliche Linux-Archiv. |
| Raspberry Pi ARM64 | Nativer Build und Messung mit HDMI-Ausgabe, Video-Decodierung und CSI- oder USB-Kamera. |
| macOS Intel | Gemeinsames Archiv auf dem vorhandenen Sonoma-Mac neu bauen und Mapping, Audio, Kamera, Fensteraufnahme und eGPU-Setup durchtesten. |
| Apple Silicon | Den gemeinsamen arm64-Installer mit gültigen Homebrew-Abhängigkeiten ausführen, anschließend Kamera, Fensteraufnahme, Plugins und Projektionsausgabe prüfen. |
| Windows | POSIX-Pfade wie `dlopen`, `fork`/`posix_spawn`, Termios, GIO Unix und Linux-Capture durch Plattformadapter ersetzen. Architektur, Toolchain und GStreamer-Runtime festlegen. Kamera, Fensteraufnahme und native Plugin-Formate separat prüfen. |

Für eine Release-Matrix sollte jede Plattform den Build, das Laden eines
alten Projekts, Screenshots der Dialoge, je eine Video-/Kameraquelle,
den Demo-Shader und einen zweiten Projektionsausgang prüfen. Linux-x86-64,
Pi-ARM64, macOS-x86_64 und macOS-arm64 bleiben getrennte Binärartefakte
aus derselben Quelle. Signierschlüssel bleiben außerhalb des Repositories.
