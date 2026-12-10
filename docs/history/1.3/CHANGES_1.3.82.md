# MAPPER 1.3.82 BETA — Projektionsflaechen im O-Menue

* Drei O-Modi: MONITORE (physische SDL-Rechtecke), PROJEKTION (vier frei ziehbare Ecken fuer Ausgabe pro Projektor), MEDIEN (bisheriger Quell-Crop und Medien-Editing).
* Die vier kalibrierten Projektor-Ecken werden auf Ausgabepixel normiert und mit T-Zeilen im bestehenden Sessionformat v19 gespeichert. Alte Sessions ohne T funktionieren.
* Kein zusaetzlicher Renderpass: vorhandene projektive Quads fuer geteilte Medien und perspektivisches Vertex-Mapping fuer lokale Legacy-Quellen (z.B. Physarum).
* Projektionsflaechen lassen sich verschieben, individuell verzerren und zur Rechteckform zuruecksetzen. Physische SDL-Monitorrahmen bleiben unveraendert.
* Keine Aenderung an privatem Physarum oder Blobtracker.
* Vorsicht: Layer, die noch im lokalen Legacy-Modus ohne Canvas-Mapping liegen, koennen eine eigene unabhaengige Geometrie behalten.
* Kein vollstaendiger SDL/GStreamer Build in der Release-Umgebung. Ungetestete Beta.
* O-Kalibrierung in Geometrie-Undo/Redo aufgenommen.
