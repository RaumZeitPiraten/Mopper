# MAPPER 1.4.2 BETA – Pi 4 / Pi 5 Performance, erster Schritt

Zielgeraete: Raspberry Pi 4 / Pi 5 (aarch64 und armv7). Pi 3 ist keine
Entwicklungs-/Performance-Zielplattform mehr. Desktop FULL/LITE bleiben erhalten.

## Änderungen im tatsächlichen Renderpfad

1. **Ein dekodierter Frame, mehrere Projektoren:** GStreamer veröffentlicht
   pro `SharedMediaSource` einen unveränderlichen `shared_ptr`-Snapshot.
   Alle Layers lesen diesen Frame ohne zusätzliche vollständige CPU-Kopien.
   Die GPU-Uploads bleiben zunächst je Layer erhalten (kompatibel mit
   getrennten OpenGL-Kontexten); bei aktivierter Einflussmaske wird weiterhin
   genau für den betreffenden Layer kopiert. Die Decodier-Thread-Sperre wird
   nicht mehr während der GPU-Übertragung gehalten.
2. **Weniger Textur-Neuallokation:** Bei I420-Video werden nun Y **und** U/V
   bei identischer Größe mit `glTexSubImage2D` aktualisiert. Nur bei
   Größen-/Formatwechsel erfolgt eine neue Speicherallokation.
3. **FX-Unschärfe:** Mipmaps werden nur neu berechnet, wenn eine neue
   Videoframe-Generation/Quelltextur vorliegt. Bei unverändertem Bild wird die
   vorhandene Mipmap verwendet. Die übrigen FX (Helligkeit, Sättigung,
   Invertieren, Luma, Maske, Blend) laufen wie bisher in der GPU-Pixelpipeline.
4. **Messwerte:** `MAPPER_VIDEO_PROFILE=1` aktiviert 5-Sekunden-Statistik für
   Frame-Uploads, vermiedene CPU-Kopien, Einflusskopien, GPU-Uploadmenge,
   Textur-Neuallokationen, Mipmap-Neuberechnung. Die Werte sind Host-Zähler,
   keine echten GPU-Timer; sie dürfen nicht als garantierte FPS interpretiert werden.

Nicht verändert: Videodecoder-Auswahl, GStreamer-Pipelines, Projektor-Warp,
Sessions, Plugin-API, Physarum-GPU-Kontexte, Updateformat, Bedienoberfläche.

## Test/Rollback

Session sichern. Mit identischen Medien und Monitoren unter 1.4.1 und 1.4.2
je mindestens 30 Sekunden vergleichen. Beginne mit 5 Videos auf 480p/720p,
danach 2 Projektoren, dann FX-Unschärfe. Nicht gleichzeitig im ersten Versuch
alle Effekte und Physarum aktivieren. Ausführung:

    MAPPER_VIDEO_PROFILE=1 ~/.local/share/mapper/run.sh --windowed 2>&1 | tee ~/mapper-142-performance.log

Nach etwa 30 Sekunden:

    grep -E '\[Performance\]|\[Video-1.4.2\]' ~/mapper-142-performance.log | tail -n 25

Wenn Probleme: auf vorherige Version über MAPPER-Update-Rollback wechseln,
oder die Session vorher sichern und die alte 1.4.1-Release-Version wählen.

## Testgrenzen

Der Quelltest der immutablen Frame-Mailbox (auch mit parallel laufendem
Producer) kann auf dem Entwicklungsrechner kompiliert und ausgeführt werden.
Der vollständige C++-Build mit SDL2/GStreamer und die Tests auf Pi 4/5 müssen
noch auf Geräten mit den Grafiktreibern erfolgen. Kein Zero-Copy/DMA-BUF
behauptet und keine GPU-Compute-Beschleunigung für Video-Decode behauptet.
