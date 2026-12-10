# GPU, eGPU und Projektion

## Rendering der Hauptanwendung

MOPPER nutzt SDL2 für Fenster und Displays, OpenGL/GLSL für Mapping,
Video-Texturen, Blend-Modi und Shader sowie GStreamer für Medien.
Am Mac wird ein Legacy-Kontext (OpenGL 2.1) verwendet. Auf dem M5
meldete sich dieser Kontext als `2.1 Metal`. Das ist die Kennung von
Apples OpenGL-Implementierung, kein eigenes Metal-Rendering-Backend
in MOPPER. Der Mac-Build bietet keinen OpenGL-Compute-Pfad.

Beim Start aus dem Terminal zeigt die Zeile `[Video-GL]` OpenGL-Version,
Renderer und verfügbare Synchronisationsfunktionen. Der Startdialog
listet außerdem die von SDL erkannten Monitore. In MOPPER zeigt **O**
das Fenster für Displays und Projektionsausgänge. Die Video-Decodierung
hängt von den installierten GStreamer-Plug-ins und vom Medienformat ab.
Eine bestimmte Hardware-Decodierung wird nicht erzwungen.

## Intel-Mac und eGPU

Apple beschreibt eGPU-Unterstützung für Intel-Macs mit Thunderbolt 3
und kompatiblen AMD-Konfigurationen. Als RX-560-Beispiel listet Apple
den Sonnet Radeon RX 560 eGFX Breakaway Puck. Eine im Systembericht
sichtbare GPU allein bestätigt noch nicht, dass der konkrete
OpenGL-Kontext einer MOPPER-Ausgabe auf ihr läuft.

- eGPU und Projektor vor dem Start anschließen. Für einen Vergleich
  den Projektor direkt an die eGPU anschließen und macOS als
  erweiterten Desktop konfigurieren.
- Falls Finder unter **Informationen** zu MOPPER die Option
  **Externe GPU bevorzugen** anbietet, lässt sich damit ein zweiter
  Vergleichslauf durchführen. Die Hauptanwendung wählt die GPU
  nicht selbst per Geräteliste aus.
- Den Test mit **O**, einem Testbild und anschließend mit den
  tatsächlich benötigten Videos, Shadern und Ausgängen wiederholen.
  Rendererkennung und Bildrate pro Aufbau dokumentieren.
- Hotplug, gleichzeitige Ausgaben an GPUs verschiedener Adapter,
  Frame-Transport über mehrere GPUs und konkrete Bildraten sind
  nicht als unterstützt getestet. Die Kontextteilung beim
  Mehrprojektorbetrieb ist deshalb auf der jeweiligen Anlage zu prüfen.

Quelle: https://support.apple.com/de-de/102363

## Apple Silicon, Linux und separate GPU-Plugins

Apple Silicons integrierte GPU ist im bisherigen M5-Einzelstand erprobt.
Der Apple-eGPU-Pfad ist auf Intel beschränkt. Unter Linux hängt die GPU-
Auswahl von den installierten Treibern, dem Window-System und dem
OpenGL-Kontext ab. Auf dem Raspberry Pi bestimmt die konkrete Mesa-
und Display-Konfiguration, was verfügbar ist.

Native Plugins laufen außerhalb des Grafik-Backends der Hauptanwendung.
Das separat vertriebene Physarum-Metal-Plugin berechnet seine Simulation
in Metal und reicht das Bild als OpenGL-Textur an MOPPER. Der Intel-Port
versucht eine erkannte Radeon RX 560 zu verwenden und behandelt deren
separaten Grafikspeicher explizit. Dafür gibt es kein eingebautes eGPU-
Versprechen für MOPPERs Hauptkontext. Die OpenGL-4.3-Compute-Version
aus Linux benötigt für macOS den separaten Metal-Port.
