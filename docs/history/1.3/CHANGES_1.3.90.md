# MAPPER 1.3.90 BETA – REMOTE QR direkt in MAPPER

- SYSTEM/Pie: TABLET wurde zu **REMOTE** umbenannt; auch im Werkzeugfenster.
- QR-Code wird **direkt im aktiven SDL/OpenGL-Fenster am Mauszeiger** gezeichnet.
  Kein Tkinter-Dialog und kein externer Bildbetrachter mehr.
- Mausrad vergroessert/verkleinert QR; Mausklick schliesst nur die QR-Anzeige,
  **nicht** die weiterhin laufende Fernbedienung.
- Der Kopplungs-Code wird offline ueber den bereits mitgelieferten Python-QR-Encoder
  in eine nutzerprivate temporaere Bitmap-Matrix gewandelt.
- Server bleibt deaktiviert, bis SYSTEM -> REMOTE aktiviert wird. Derselbe
  Zugangsschluessel bleibt bis REMOTE deaktiviert wird gueltig.
- MAPPER 1.3.89 Weboberflaeche und Quellsteuerung unveraendert.
