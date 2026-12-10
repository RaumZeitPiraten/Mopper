# MOPPER 1.4.27 · plattformübergreifender Entwicklerstand

MOPPER ist das Projektions- und Mapping-Werkzeug der RaumZeitPiraten.
Dieses Archiv führt den veröffentlichten Linux-Quellstand
**MOPPER 1.4.27 (universal)** und dessen macOS-Portierungen in einem
Quellbaum zusammen. Die Datei `VERSION` bleibt bei `1.4.27`.
Der historische Name des Programmbinaries ist `pimapper-modular`.

| Zielsystem | Build und Stand |
| --- | --- |
| Linux x86-64 | Ursprünglicher Zielpfad über `build.sh` / `install.sh`. Einzeltests auf Linux x86-64 durchgeführt. |
| Raspberry Pi ARM64 | Ursprünglicher Linux-Zielpfad mit Pi-Kameraoption. Build und Hardwaretest dieses Archivstands stehen aus. |
| macOS Intel | Vorheriger Einzelstand auf Mac mini 2018 mit Sonoma 14.1.1 erfolgreich gebaut und gestartet. Zusammengeführtes Archiv noch nicht auf diesem Mac gebaut. |
| macOS Apple Silicon | Vorheriger Einzelstand auf M5 erfolgreich gestartet. Eingebaute Kamera und separater Blobtracker dort erprobt. Zusammengeführtes Archiv noch nicht auf Apple Silicon gebaut. |
| Windows | Perspektivisches Ziel. Es gibt noch keinen Windows-Build. |

## Einstieg

- [Build und Installation für Linux und macOS](docs/BUILD.md)
- [Herkunft und macOS-Portierung im Detail](docs/MACOS-PORT.md)
- [GPU, eGPU und Projektionsausgabe](docs/GPU.md)
- [Bekannte Fehler, Einschränkungen und Teststand](docs/STATUS.md)
- [Portierungsplan für weitere Plattformen](docs/PORTABILITY.md)

Dieses Archiv ist als Inhalt eines GitHub-Repositories und als Quellarchiv
für einen Release gedacht. Der äußere ZIP-Ordner ist der Repository-Stamm.
Die mitgelieferten Linux-Release- und Installationsskripte sind weiterhin
vorhanden. Die ursprüngliche README mit historischen Versionsangaben und
Funktionsbeschreibungen befindet sich in [README-upstream.md](README-upstream.md).

## Umfang und Veröffentlichung

Enthalten sind der vollständige Quellbaum der öffentlichen Hauptanwendung,
der Demo-Shader, das Remote-Frontend, die vorhandenen Tests sowie die Build-,
Start-, Installations-, Autostart- und Update-Skripte. Physarum, Blobtracker
und die CHIMERA-Varianten sind separate Plugin-Projekte und werden unabhängig
gepflegt und verteilt.

Die Datei `trusted_pubkey.pem` ist der öffentliche Verifikationsschlüssel
des vorhandenen Linux-Updatekanals. Für die lokale Erstellung der macOS-App
wird Ad-hoc-Signierung genutzt. Das Archiv enthält keine privaten
Signaturschlüssel, Zugangsdaten, Nutzerkonfigurationen oder Sessions.

Im öffentlichen 1.4.27-Ausgangsarchiv liegt keine eigenständige Lizenzdatei
für die Hauptanwendung vor. Vor einer öffentlichen GitHub-Freigabe sollte
die von den Rechteinhabern gewählte Lizenz ergänzt werden. Vorhandene
Drittlizenzen und Hinweise bleiben im Quellbaum erhalten, unter anderem
für IBM Plex, die QR-Code-Bibliothek und stb_truetype.
