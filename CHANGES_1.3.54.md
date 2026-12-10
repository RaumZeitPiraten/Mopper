# MAPPER 1.3.54 BETA

- MIC-Impulse und MIC-Schalter: Datei-Videos stoppen spaetestens am Ende des getrimmten Segments bzw. bei EOS. Kein unendliches Neu-Loopen eines ausgeloesten Videos. Ungetriggerte Videos loopen weiter.
- Trigger-Start setzt den pausierten Zustand des Datei-Decoders sauber zurueck; EDIT zeigt die Medien weiterhin zum Mapping.
- LITE/FULL: Der Blobtracker ist optional und darf ein Update nicht blockieren, wenn OpenCV fehlt oder das Filter-Build fehlschlaegt.
- Bei Systemen mit weniger als ca. 1,5 GB RAM kompiliert MAPPER mit -O1, um den Speicherbedarf des Builds auf dem Raspberry Pi 3 zu reduzieren.
- Das genaue Updateproblem eines bestimmten Pi 3 kann ohne dessen Update-Protokoll nicht bestaetigt werden.
