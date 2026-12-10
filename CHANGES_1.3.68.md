# MAPPER 1.3.68 BETA – lokale Plugins (experimentell)

- SYSTEM > PLUGINS: **INSTALLIEREN / VERWALTEN** ohne Onlinekatalog, Download,
  Passwortdialog oder automatischen Plugin-Updater.
- Das neue `plugin_manager.py` importiert ausgewählte lokale ZIP-Dateien,
  zeigt installierte Plugins an und kann sie entfernen.
- Bestehende signierte Physarum-1.x-Pakete bleiben kompatibel und werden weiterhin
  per Ed25519 verifiziert; `private-plugins`-Sessionpfade bleiben erhalten.
- Blobtracker kann aus dem separat bereitgestellten Archiv
  `MAPPER_Blobtracker_PLUGIN_LOKAL_0.3.zip` installiert werden. Ist der Filter
  bereits mit MAPPER kompiliert, wird er übernommen; anderenfalls werden
  OpenCV/GStreamer-Entwicklungsbibliotheken benötigt.
- Einfache Shader-Plugins können mit `mapper-local-plugin-v1`-Manifest aus einem
  lokalen ZIP importiert werden. Nur konfigurierbare Assets/Shader, keine
  beliebigen Installationsskripte und keine automatische Serverkommunikation.
- QUELLE > PLUGIN > AUSWAEHLEN zeigt installierte Physarum-/Shader-Presets und
  Blobtracker, wenn die lokale Filterdatei vorhanden ist.
- Alte Katalog-Pie-Befehle leiten aus Kompatibilitätsgründen auf die lokale
  Pluginverwaltung um.

## Einschränkungen
- Ein vollständiger SDL/GStreamer-Build auf einem Zielsystem ist noch nötig.
- Keine Änderung an der MAPPER-Projektions- oder Simulationslogik.
- Die separate **Physarum 1.0.1 ORGANIK EXPERIMENT** wird absichtlich nicht
  in die öffentlichen MAPPER-Archive aufgenommen.
- Native Plugins können Code ausführen. Nur selbst gewählte, vertrauenswürdige
  Pluginarchive installieren.
