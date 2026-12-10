# Teststand, Fehler und Funktionsgrenzen

| Bereich | Stand |
| --- | --- |
| Einzelstand Intel | Build und Start auf Mac mini 2018 mit Sonoma 14.1.1 vom Anwender bestätigt. Die frühere fehlerhafte `lipo`-Argumentfolge ist in diesem Archiv korrigiert. |
| Einzelstand M5 | Start sowie internes Kamerabild und Blobtracker über direkt gestartete Kameraquelle bestätigt. Plugin-Dialog nach Umstellung bestätigt. Der letzte Menüfix für die Kamera ist im zusammengeführten Quellstand enthalten. |
| Gemeinsames Archiv | Shell-Syntax, Paketinhalt, Plist-Struktur und ausgewählte Linux-Einzeltests geprüft. Neu kombinierte App-Paketierung und beide macOS-Installer stehen auf den Zielgeräten zur Prüfung. |
| Linux x86-64 und Pi ARM64 | Ursprüngliche Build- und Installationspfade erhalten. Keine vollständige Neuinstallation auf Linux bzw. Raspberry Pi im Rahmen dieses Archivs. |
| Windows | Kein Build, Installer oder getesteter Support. |

## Offene Punkte und technische Grenzen

- **Dialoge.** Kernfunktionen für Bild-/Videodateien, Plugins und Kameras
  verwenden Mac-Dialoge. Die Fensteraufnahme-Auswahl und weitere Helfer
  wie Session-, Konvertierungs- oder Plugin-Verwaltungsdialoge können
  weiterhin Zenity benötigen. Deren Anzeige kann insbesondere aus Vollbild
  und bei unterschiedlichen GTK-Installationen variieren.
- **Kamera.** macOS-Quellen verwenden AVFoundation-Indizes. Ein
  Gerätewechsel kann die Indexreihenfolge ändern. Für Kamera und Mikrofon
  braucht MOPPER die macOS-Freigaben. Raspberry-Pi-CSI und Linux-V4L2
  stehen ausschließlich auf den entsprechenden Linux-Systemen zur Verfügung.
- **Fensteraufnahme.** ScreenCaptureKit erfordert die macOS-Freigabe
  für die Bildschirmaufnahme. Fenstertitel und Fenster-IDs können
  sich ändern. Eine Session mit einer alten ID kann eine erneute
  Auswahl benötigen. Linux-Quellen vom Typ X11/Wayland und Mac-
  Fensterquellen sind plattformspezifisch.
- **Video.** Die Wiedergabe hängt von Decoder-Plug-ins und Codec ab.
  Der HTTP-MJPEG-Test lieferte in einem früheren Linux-Lauf sowohl im
  Ausgangsarchiv als auch im Port keinen Frame. Live-IP-Kameras sind
  mit der tatsächlich verwendeten Kamera und GStreamer-Version zu prüfen.
- **GLSL und Projektoren.** Der Mac-Legacy-Kontext begrenzt neuere
  Desktop-GLSL-Funktionen. Mehrprojektorlast, VSync und mehrere
  Grafikadapter brauchen einen Test vor Ort.
- **Plugins.** Das öffentliche Archiv liefert MapperDemo mit.
  Separate Plugins müssen zur Plattform und Architektur passen.
  Die Linux-OpenGL-Compute-Version von Physarum läuft auf macOS
  über ihren eigenen Compute-Pfad nicht. Für Physarum gibt es
  separate Metal-Ports. Blobtracker und Stimmen-Plugins werden
  unabhängig gebaut. Der Linux-orientierte Plugin-Verwalter ist
  kein generischer macOS-Build-Installer für native Plugins.
- **Updates.** Linux behält den signierten Update- und Rollback-Pfad.
  macOS hat derzeit keine signierten Update-Manifeste, keinen
  In-App-Rollback und keine notarisierten Distributionspakete.
- **Autostart.** Installations- und Autostart-Skripte des
  ursprünglichen Linux-Archivs sind enthalten. Für macOS gibt es
  keinen LaunchAgent im Projekt. Die erstellte App kann über
  die macOS-Anmeldeobjekte gestartet werden.
- **Abschalt-Timer.** Die macOS-Umsetzung ruft System Events über
  osascript auf. Sie hängt von der Automatisierungsfreigabe ab.
  Der Linux-Pfad verwendet weiterhin systemctl.
- **Alte Versionsanzeige.** Ein Starttext im Terminal enthält
  eine historische 1.3.5-Zeile. Die Release-Basis ist 1.4.27.
