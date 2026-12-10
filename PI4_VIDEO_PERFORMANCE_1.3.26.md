# MAPPER LITE 1.3.26 – Raspberry Pi 4, Performance-Test

Die bisherige 1.3.25 startet und loopt auch 5 Videos stabil, lief mit ca. 9–12 FPS.
Das bisherige Log `Upload 76–95 ms` umfasst mehrere Arbeitsphasen;
allein daraus war die Ursache nicht eindeutig zuzuordnen.

## Änderungen (nur LITE)

- I420-U- und V-Texturen werden bei gleichbleibender Auflösung mittels
  `glTexSubImage2D` aktualisiert, statt bei jedem Frame erneut allokiert.
  Die Y-Plane verwendete diesen Ansatz bereits.
- Zusätzliche `[Video-Profil]`-Meldung bei FPS < 35, durchschnittliche Zeiten
  **pro MAPPER-Frame** (nicht pro Videolayer):
  - Bus: `layer_poll_bus()` inklusive GStreamer-Zeitabfragen
  - Frame-Kopie: Übernahme gemeinsam dekodierter Puffer in Layerpuffer
  - GL-Textur: Layer-Mutex + Pixeldatenprüfung + glTexImage/SubImage
  - Rest: z. B. Canvas-Initialisierung, Kamera/Influence-Poll
- Preroll, EOS, Loop, Videodecoder, Kameras, Frame-Unpacking und
  Sessiondaten sind unverändert.

## Installation

1. MAPPER beenden, Paket entpacken.
2. Im Ordner `MAPPER_v1.3.26_LITE_PI4_PERFORMANCE_TEST` `bash install.sh`
   ausführen; wird auf dem Raspberry Pi kompiliert. Alte Releases bleiben.
3. Mit derselben Session und denselben 5 Videos wie in 1.3.25 testen.

```
~/.local/share/mapper/run.sh --windowed 2>&1 | tee ~/mapper-video-1326.log
```

Nach ca. 20 s:

```
grep -E '\[Performance\]|\[Video-Profil\]' ~/mapper-video-1326.log | tail -n 12
```

FPS sowie Upload/Bus/GL-Textur vergleichen; eine Verbesserung ist noch
nicht nachgewiesen. Falls es schlechter wird, MAPPER schließen und vorherige
Version wieder aktivieren:

```
ls -ld ~/.local/share/mapper/releases/1.3.25-lite
ln -sfn releases/1.3.25-lite ~/.local/share/mapper/current.new
mv -Tf ~/.local/share/mapper/current.new ~/.local/share/mapper/current
```

Beta: auf Raspberry Pi kompilieren/testen, nicht auf öffentlichen
Update-Server hochladen.
