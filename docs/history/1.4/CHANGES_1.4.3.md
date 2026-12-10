# MAPPER 1.4.3 – Video-Profiler (Pi 4 / Pi 5)

- Bei `MAPPER_VIDEO_PROFILE=1` alle 5 Sekunden Render-FPS und die bisherige CPU-Phasenmessung ausgeben.
- Zusaetzlich `[Video-Quelle]`: pro Quellpfad die **tatsaechlich hochgeladenen** Dimensionen, I420/RGBA, Anzahl Layer-Uploads, Bytes und CPU-Zeit fuer GL-Befehlsuebergabe (keine GPU-Laufzeit).
- `[Video-Decoder]`: getrennte Zaehlung von dekodierten GStreamer-Samples je gemeinsamer Quelle sowie ausgehandelte Dekoder-Aufloesung und Pixelformat. Threaduebergreifende Zaehler sind atomar.
- Unterscheidung zwischen Mediendekodierung, mehrfacher Layer-Texturaktualisierung und Render-FPS.
- Keine Aenderung von GStreamer-Pipeline, Shader, Warping, Plugin-API oder Physarum.
- Die bisherigen 1.4.2 Optimierungen bleiben aktiv.

Zur Messung:

```
MAPPER_VIDEO_PROFILE=1 ~/.local/share/mapper/run.sh --windowed 2>&1 | tee ~/mapper-143-performance.log
grep -E '\[Performance\]|\[Video-' ~/mapper-143-performance.log | tail -n 90
```

Die gemeldete `GL-Aufruf-CPU`-Zeit ist nur die Dauer des OpenGL-Aufrufs auf der CPU, nicht die Zeit, die die GPU fuer die Uebertragung benoetigt. Nicht als Hardware-DMA-/Zero-Copy-Profiling interpretieren.

Testgrenze: Volle C++-Kompilierung und Hardwaretest muessen auf Pi 4 bzw. Pi 5 erfolgen.
