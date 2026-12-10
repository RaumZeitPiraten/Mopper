# MOPPER 1.4.39 Universal (Stabilitäts-Beta)

Gemeldeter Pi-5-Absturz: GLib ERROR "video meta uses 720x720 instead of 716x720".
Die konkrete auslösende Bibliothek ist noch nicht bestätigt.

- ARM (Pi 4/5): Libav-Videodecoder erhalten direkt beim dynamischen Anlegen
  direct-rendering=false, sofern das Element die boolesche Property anbietet.
  Dadurch wird die decoder-interne Allocation/Copy-Route verwendet, statt
  direkte GStreamer-Puffer zu beschreiben. Decoder-Rank und -Auswahl bleiben
  unverändert. Kann zusätzliche Kopierlast verursachen.
- x86 bleibt standardmäßig unverändert. Diagnose-Override vor Programmstart:
  MAPPER_VIDEO_DIRECT_RENDERING=0 (sicherer Pfad), =1 (normaler Decoder-Default).
- Appsink: Bei kleinen positiven Padding-Differenzen, gleicher Pixelform und
  Null-Crop-Ursprung wird mit den Meta-Maßen gemappt, aber nur die sichtbare
  Caps-Fläche zeilenweise übernommen. Original-Metadaten bleiben unangetastet.
- Nicht passende Formate/Dimensionen bzw. zu kurze gemappte Ebenen werden
  verworfen, ohne den gesamten Stream wegen eines einzelnen Frames zu stoppen.
- Rate-limitierte [Video-Meta]- und [Video-Decoder]-Protokolle mit Quelle.
- Keine Änderung an Dateien, Proxys, Session-Format, Triggern, Renderlogik.

Test: tatsächliche native Unpack- und Decoder-Callback-Funktionen mit
GStreamer-Testdoubles (716x720 in 720x720 I420, falsches Format, zu kleine
Puffer, Crop, negative Stride, regulärer Frame, Decoder-Override).
Timeline- und EDIT-Rahmen-Regressionstests bestanden.
Ein vollständiger Build und der Pi-spezifische Decoder-Praxistest sind hier
nicht möglich (GStreamer-/SDL-Entwicklungsbibliotheken und libav Plugin fehlen).
Das Update ist eine gezielte Hypothese, keine bestätigte Ursachenbehebung.

Bei erneutem Fehler bitte:
grep -alF 'video meta uses' /usr/lib/aarch64-linux-gnu/gstreamer-1.0/*.so /usr/lib/aarch64-linux-gnu/libgst*.so.*
tail -n 80 ~/mopper-crash.log
