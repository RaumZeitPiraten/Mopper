# MAPPER 1.3.75 BETA – Blobtracker 0.5 Qualitätsanbindung

Basis: MAPPER 1.3.74. Physarum, Update-Schlüssel und alle anderen FX unverändert.

- USB-Kamera-Blob-FX: entfernt festes Downscaling auf 320 × 200, gibt die
  Auflösung des bereits geteilten Capture-Streams an den Filter durch.
  Die Kameraaufnahme wird NICHT vervielfacht. Der normale Kameraweg bleibt wie vorher.
- Neuer BLOBTRACKER-FX-Slider für Ausgabequalität: 0=Schnell, 1=Normal,
  2=Fein. Übergabe an optionales Plugin-Property `render-quality`.
- Session Z-Feld um einen optionalen letzten Integer erweitert;
  alte Sessions bleiben lesbar, neue werden mit Standard 2 geladen.
- Kein Eingriff in Physarum oder das alte Plugin-/Updater-Format.
- Blobtracker 0.5 weiterhin separat als lokale Plugin-ZIP installieren.

Nicht als vollständiger Build oder Raspberry-Pi-Hardwaretest geprüft.
