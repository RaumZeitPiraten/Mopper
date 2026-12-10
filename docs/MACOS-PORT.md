# Basis und Änderungen des macOS-Ports

## Herkunft

- Öffentlicher Ausgangsstand: **MOPPER 1.4.27 universal**, `RELEASE_VARIANT`
  = `universal`, von den RaumZeitPiraten.
- Originalarchiv: https://mapper.ellerich.eu/downloads/MOPPER_1.4.27_UNIVERSAL_INSTALLATION.zip
- SHA-256 des für den Vergleich verwendeten Downloads:
  `4b31bb0180c1e28ce7ae3f0275c0367142ca8cafcc71480d252884ecbe9e8904`.
- Die Original-Release-Historie und die öffentlichen Demo-Dateien sind
  enthalten. Es wurde keine neue Upstream-Versionsnummer vergeben.
- Der gemeinsame Quellbaum enthält die dokumentierten Korrekturen aus
  der Intel- und M5-Begleitung. Die Arbeitskopien auf den beiden Macs
  wurden nicht neu eingelesen. Lokale Änderungen außerhalb der hier
  dokumentierten Schritte können daher abweichen.

## Änderungen gegenüber dem veröffentlichten 1.4.27-Archiv

| Datei/Bereich | Änderung |
| --- | --- |
| `build.sh` | Darwin-Zweig mit clang++, Objective-C++/ARC und Apple-Frameworks. Native Architekturen wählen ihre getrennten Paketmanager-Pfade. Der Linux-Build bleibt die ursprüngliche C++17-Zeile. |
| `install-macos.command`, `install-intel.command`, `scripts/package-macos.sh`, `run.sh` | Native Abhängigkeiten, Prüfung der GStreamer-Elemente und Mach-O-Architektur. Ein App-Starter in `Contents/MacOS`, Binary, Fonts, Demo-Module, Python-Helfer, Remote-Frontend und öffentlicher Schlüssel in `Contents/Resources`. Lokale App-Signierung, Plist-Prüfung, Startprüfung über `--help`. Finder-Start setzt den passenden Paketmanager-Pfad. |
| OpenGL in `pimapper-modular.cpp` | macOS fordert den SDL-Legacy-Kontext 2.1 an. Die Framebuffer-Funktionen und optionales Mipmap werden mit EXT-Namen über SDL aufgelöst. Das Haupt- und das Displays-Fenster teilen die vorhandene OpenGL-Kontextlogik. |
| `pm_executable_path.h`, `pimapper-modular.cpp`, `pm_ui_font.h` | `_NSGetExecutablePath` auf macOS, `/proc/self/exe` auf Linux. Ressourcen-, Font-, Helfer- und Session-Neustartpfade nutzen den zentralen Helfer. Darwin-Prozesse verwenden `_NSGetEnviron`. Der Zeitstempel im Vorschau-Cache wird vor `std::to_string` explizit konvertiert. |
| Kamera in `pimapper-modular.cpp` und `pm_macos_capture.mm` | AVFoundation-Geräteliste und GStreamer `avfvideosrc` für Kameraebenen und F4-Maskenkamera. Originalbild und Blobtracker können denselben Stream über GStreamer intervideo verwenden. `/dev/videoN` bleibt als logischer Quellenbezeichner für die Session erhalten. V4L2 und CSI-Abfrage sind Linux-spezifisch. |
| Fensteraufnahme in `pm_macos_capture.h/.mm`, `pm_window_capture.h` und `pimapper-modular.cpp` | ScreenCaptureKit erfasst ausgewählte Fenster. Frames gehen über GStreamer appsrc in den vorhandenen Medienpfad. `window:mac:<ID>` ist der macOS-Quellentyp. Linux behält Wayland-Portal/PipeWire und X11. |
| Dialoge in `pm_macos_capture.mm` und `pimapper-modular.cpp` | Native Dateiauswahl über NSOpenPanel. Plugin- und Kameraauswahl verwenden SDL-Nachrichtenfenster. Eine einzige verfügbare Kamera wird direkt gewählt. Fensteraufnahme-Auswahl und einige Python-Helfer verwenden weiterhin Zenity. |
| Serielle Trigger in `pimapper-modular.cpp` | macOS sucht nach typischen `/dev/cu.*`-USB-Geräten. `--serial-port` bleibt verfügbar. Linux verwendet weiterhin `/dev/ttyUSB*` und `/dev/ttyACM*`. |
| Systemintegration in `pimapper-modular.cpp` und Bundle-Plist | Abschalt-Timer verwendet macOS System Events. Die App deklariert Kamera-, Mikrofon-, Automatisierungs- und Netzwerkzugriff. Signierte Linux-Updates und Rollback sind im macOS-Menü durch einen Hinweis ersetzt. |

Im Lauf der begleiteten Tests wurden außerdem die GStreamer-Elementnamen,
die Reihenfolge der `lipo`-Argumente, die App-Ressourcenpfade, die OpenGL-
Symbolauflösung und der zuvor stille Kamera-/Plugin-Auswahldialog korrigiert.
Der ältere Starttext im Terminal kann noch eine historische Versionsnummer
ausgeben. Maßgeblich sind `VERSION` und die Anzeige im Systemmenü.
