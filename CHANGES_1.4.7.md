# MAPPER 1.4.7 BETA – optionaler PBO-Upload

- MAPPER_VIDEO_PBO=1 mit MAPPER_VIDEO_TEX_BUFFERS=1 aktiviert einen PBO-Testpfad fuer bestehende I420-Dateivideotexturen im einzigen Ausgabekontext.
- Ein PBO wird je Upload per glBufferData mit dem gepackten I420-Frame neu befuellt, die drei Texturupdates verwenden Offsets. Kein Zero-Copy, keine persistenten Maps, keine zusaetzlichen Sync-Fences; GPU-Treiber kann intern kopieren oder warten.
- Texturallokation, Resize, Kameras, HTTP, Bilder, Testquellen und Mehrkontextbetrieb bleiben beim Standardpfad. Nach GL-Fehler wird der experimentelle Pfad deaktiviert. PBO wird vor Kontextabbau freigegeben.
- [Video-PBO] zeigt Aktivierung, Uploads und Fallback. PBO-MiB ist die zusaetzliche angeforderte Staging-Datenmenge; CPU-Kopien vermieden bezieht sich weiterhin nur auf die Mailbox-Kopie.
- Test A: MAPPER_VIDEO_PBO=0 MAPPER_VIDEO_TEX_BUFFERS=1 MAPPER_VIDEO_PROFILE=1; Test P: dasselbe mit PBO=1. Gleiche Session, kuehle Starttemperatur, Takt/Throttling waehrend des Laufes protokollieren.
- Lokaler C++/SDL-OpenGL 2.1 llvmpipe-Test: 120 Frames, Wechsel PBO/Direkt, exakte I420-Readbacks mit ungeraden Dimensionen, Resize, Freigabe und Fehler-Fallback. Kein vollstaendiger MAPPER-Build oder Pi-Hardwaretest.
