# Build und Installation

## Linux x86-64 und Raspberry Pi ARM64

Auf Debian, Ubuntu und Raspberry Pi OS (64 Bit) nutzt der Build einen
C++17-fähigen GCC-Compiler, pkg-config, SDL2, SDL2_image, GStreamer mit
App- und Video-API, GLib/GIO mit GIO Unix und Desktop-OpenGL.

Für einen Build direkt im Quellenordner:

```bash
sudo apt install build-essential pkg-config libsdl2-dev libsdl2-image-dev \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libglib2.0-dev libgl-dev
bash build.sh --universal
bash run.sh --windowed
```

Der vollständige Installer `bash install.sh` prüft und installiert die
zusätzlichen Laufzeitpakete und richtet Desktop-Start, Release-Verzeichnis
und den vorhandenen Linux-Updater ein. Für einen Test aus dem Arbeitsbaum
eignet sich der direkte Build oben. Je nach Funktion braucht die Laufzeit
auch Python 3, FFmpeg/ffprobe, Zenity, die GStreamer-Plug-ins Base, Good, Bad
und libav sowie für Desktop-Capture PipeWire/xdg-desktop-portal oder X11.
Auf Pi ARM64 nutzt der Installer zusätzlich `gstreamer1.0-libcamera` für
CSI-Kameras. Hardware und Paketnamen hängen von der Distribution ab.

`--lite`, `--full`, `--auto` und `--universal` bleiben akzeptierte
Build-Argumente. Sie führen hier zum gemeinsamen öffentlichen Build.
Zum Cross-Compile liefert dieses Archiv kein Sysroot. Der dokumentierte
Linux-Build läuft nativ auf dem Zielgerät.

## macOS Intel und Apple Silicon

Voraussetzung ist ein natives Terminal und ein hinreichend aktuelles
Apple-SDK aus Xcode bzw. den Command Line Tools. Fehlende Tools lassen sich
mit `xcode-select --install` nachinstallieren.

| Ziel | Paketverwaltung | Zielversion beim lokalen Build |
| --- | --- | --- |
| Intel `x86_64` | MacPorts unter `/opt/local` [Installationsseite](https://www.macports.org/install.php) | Sonoma 14.0 |
| Apple Silicon `arm64` | Natives Homebrew unter `/opt/homebrew` [Installationsseite](https://brew.sh) | 13.0 im Compiler. Die tatsächlich nutzbare Version kann durch die installierten Homebrew-Bibliotheken höher liegen. |

```bash
bash install-macos.command
./MOPPER.app/Contents/MacOS/MOPPER --windowed
```

`bash install-intel.command` ist ein kompatibler Intel-Einstieg. MacPorts
kann bei Installation der Abhängigkeiten nach dem Administratorpasswort
fragen. Homebrew wird vor dem Build separat installiert. Die App liegt
anschließend im Quellenordner und kann im Finder oder über das Dock
gestartet werden.

### Abhängigkeiten

- **MacPorts:** `pkgconfig`, `libsdl2`, `libsdl2_image`, `glib2`,
  `python312`, `ffmpeg`, `zenity`, `gstreamer1-gst-plugins-base +quartz -x11`,
  `gstreamer1-gst-plugins-bad +quartz -x11`,
  `gstreamer1-gst-plugins-good -x11 -gtk3`, `gstreamer1-gst-libav`.
  Der App-Starter stellt Python 3.12 ohne globalen `port select` bereit.
- **Homebrew:** `pkgconf`, `sdl2`, `sdl2_image`, `gstreamer`, `glib`,
  `zenity`, `ffmpeg`, `python`. Die SDL2-kompatible Homebrew-Variante ist für
  den M5-Einzelstand verwendet worden.
- **Apple-Frameworks:** OpenGL, Foundation, AppKit, UniformTypeIdentifiers,
  AVFoundation, ScreenCaptureKit, CoreMedia und CoreVideo.
- **Build-Schnittstellen:** pkg-config-Module `sdl2`, `SDL2_image`,
  `gstreamer-1.0`, `gstreamer-app-1.0`, `gstreamer-video-1.0`, `gio-2.0`,
  `gio-unix-2.0`. Der Installer prüft zusätzlich die Laufzeitelemente
  `avfvideosrc`, `intervideosrc`, `intervideosink`, `appsrc` und `appsink`.

Sind die Bibliotheken bereits installiert, lassen sich Build und Bundle
getrennt ausführen:

```bash
bash build.sh --universal
bash scripts/package-macos.sh
```

Auf macOS wird die Architektur des laufenden Systems gebaut.
`MACOSX_DEPLOYMENT_TARGET` erlaubt beim direkten Build ein anderes Ziel.
Das App-Paket übernimmt den eingebetteten Zielwert, sofern das SDK ihn
auslesen kann. Mit `otool -L ./pimapper-modular` lassen sich die
tatsächlichen Laufzeitbibliotheken kontrollieren. Die App ist lokal
Ad-hoc-signiert und verwendet weiterhin die Bibliotheken ihres Paketmanagers.
Für allgemein verteilbare Binärpakete sind Dependency-Bundling,
kompatible Deployment-Ziele, Developer-ID-Signierung und Notarisierung
ein eigener Release-Schritt.

## Skriptübersicht

| Einstieg | Zweck |
| --- | --- |
| `build.sh` | Nativer C++17-/Objective-C++-Build je nach Plattform |
| `run.sh` | Start aus dem Quellenordner |
| `install.sh` | Linux-Installation mit Paketprüfung und Desktop-Einbindung |
| `install-macos.command`, `install-intel.command` | macOS-Abhängigkeiten prüfen, kompilieren und App erstellen |
| `scripts/package-macos.sh` | Bereits gebautes macOS-Binary prüfen, verpacken und lokal signieren |
| `launcher.sh`, `autostart-launcher.sh`, `run-autostart.sh`, `pimapper-autostart.sh` | Vorhandene Linux-Start- und Autostartpfade |
| `update-ui.sh`, `updater.py` | Vorhandener signierter Linux-Updatepfad |
| `TEST_VIDEO_PIPELINE_PI4.sh` | Ursprüngliches Pi-Video-Testskript |
