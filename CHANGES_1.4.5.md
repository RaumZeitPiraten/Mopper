# MAPPER 1.4.5 BETA – Video-Texturpuffer

- Standard: 1 Textursatz. `MAPPER_VIDEO_TEX_BUFFERS=2` oder `=3` aktiviert Test mit zwei/drei Y/U/V-Saetzen fuer normale I420-Dateivideos.
- Wiederverwendung nur nach signalisiertem GL-Fence. Wenn kein Satz frei ist, bleibt das bisherige Bild aktiv; naechster Renderdurchlauf versucht den neuesten Frame.
- Bei Fence-Fehler Standardpfad pro Layer. Bei weiteren GL-Fenstern bleibt ab dann der Standardpfad bis zum Neustart aktiv. GL 3.2+ und Sync-Funktionen erforderlich.
- Puffer werden beim Entfernen des Layers in seinem Kontext freigegeben. Aufloesung und YUV/RGBA-Format pro Textursatz gespeichert.
- Logging: Video-Puffer, Video-Ausgabe (Fenster, Drawable, Viewport), Video-Intervall (reale Messdauer, Render-FPS-Mittel, Uploads/s und MiB/s). Decoder-FPS anhand echter Intervalllaenge. Alte /5s-Zaehler sind nominale Intervallzaehler.
- Keine Aenderung an Aufloesung, Decoder, Projektion, Warping, Plugins oder Layerlimit 16. Kein PBO oder DMA-BUF in dieser Beta.
- Tests: C++ Ringlogik, Mailbox, SDL/OpenGL mit Mesa llvmpipe (YUV-Readback, Wechsel und Resize), Signaturen und Pruefsummen. Vollstaendiger MAPPER-Build und Hardwaretest offen.
