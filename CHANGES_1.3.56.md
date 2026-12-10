# MAPPER 1.3.56 BETA

- Behebt getriggerte Datei-Videos, die bei mehrfacher Verwendung auf mehreren Projektoren nach EOS weiterloopen. Video-Ende stoppt jetzt alle laufenden Trigger-Kopien des gemeinsamen Decoders.
- Einmalige MIC- und ESP-NOW-Videos erhalten eine eigene Timer-Zeitbasis pro Ebene. Der Fade-In/Out-Verlauf haengt nicht mehr von unregelmaessigen GStreamer-Positionsabfragen auf langsamen Raspberry Pis ab.
- End-of-clip wird zusaetzlich unabhaengig vom GStreamer-EOS geprueft, sobald die Cliplänge bekannt ist. MIC-Impulse waehrend eines bereits laufenden Datei-Clips werden ignoriert; danach darf ein neuer Impuls wieder starten.
- Fotos, Live-Kameras, normale unge-triggerte Loops, Anzeige/Menue/Monitorsteuerung bleiben unveraendert.
- Keine veraenderten Session-Dateiformate; Tests der Zeitfunktion mit reinem C++. Hardwaretest auf Pi 3 und Desktop ausstehend.
