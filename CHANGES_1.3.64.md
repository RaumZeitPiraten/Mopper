# MAPPER 1.3.64 BETA – Zentrales Werkzeugfenster

- Neuer Hauptreiter MAPPER / SYSTEM im rahmenlosen, frei verschiebbaren Werkzeugfenster.
- MAPPER: QUELLEN (echte Layer-Z-Reihenfolge per Drag & Drop), ZEITLEISTE, QUELLE HINZUFUEGEN, FX / BILD, TRIGGER, LAYER / EBENE, AUSGABE / BEAMER, MODUL / PARAMETER, BLOBTRACKER sowie EINFLUSS / MASKE – alles einzeln einklappbar.
- SYSTEM: SESSION, SYSTEM / START mit Shutdown-Timer, UPDATE, KONVERTIERUNG, PLUGINS, DISPLAYS und WEITERE EINSTELLUNGEN.
- Einheitliche OpenGL Buttons und horizontale Slider; Scrollen mit dem Mausrad; begrenzte Fensterhoehe.
- Slider schreiben die bisherigen Layer-/Modul-Werte und Session-Daten, keine zweite Datenhaltung.
- ESP-NOW: 30 IDs direkt im Trigger-Bereich anwaehlbar; mehrere IDs pro Quelle.
- Die alten Pie-Aktionen bleiben erhalten, damit die ortsbezogene Projektionsbearbeitung weiter nutzbar ist.
- Modulparameter uAgents werden erst nach Loslassen angewendet.

Teststand: isolierte C++-Tests fuer Menue-Datenmodell und Eingaben bestanden. Kein vollstaendiger Build auf Pi oder Desktop; Zielgeraete-Test ist erforderlich.
