# MAPPER 1.4.24 BETA

Blobtracker im eigenen kontextabhaengigen Werkzeug-Reiter mit dynamischen, aufklappbaren Parametergruppen. Physarum unveraendert. Blobtracker 0.8 weiterverwenden; kein neues Plugin erforderlich. Gemeinsame Tab-Geometrie fuer Zeichnung, Klick und Fenster-HitTest.

Bei Auswahl eines Videos oder einer Kamera erscheint der Reiter BLOBTRACKER, sofern das Plugin installiert und die Quelle kompatibel ist. Schalter zum Aktivieren des FX sowohl dort als auch in MAPPER > FX. Parameter erst bei aktivem Effekt; direkte Blob-Kamera ebenfalls unter dem eigenen Reiter. Die alten Regler fuer fruehere Plugin-Versionen bleiben als Fallback. Bei inkompatibler oder geloeschter Auswahl zurueck zu MAPPER. Plugin-Gruppen aus dem vorhandenen Schema. Pie und Remote unveraendert. Die vorhandenen Modul-Reiter aus ui_tab in .cfg (z.B. PHYSARUM) bleiben bestehen. Keine neue native Plugin-ABI.

Tests: C++ Layout/Hittest bei 100/166/200 Prozent, Kontextwechsel/Stale-Drag mit isolierten echten Auswahlfunktionen und Stub-Layern, bisherige Plugin-Schema-Tests; kein vollstaendiger Build (fehlende SDL2/GStreamer/OpenCV Entwicklungsbibliotheken) oder praktischer GUI-Test.
