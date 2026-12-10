# MAPPER 1.3.87 BETA – Ausgabe (O) neu strukturiert

## ANORDNUNG
- Virtuelle Canvas-Ausschnitte pro Projektor unabhängig von physischer Ubuntu-Monitoranordnung.
- Ausschnitte direkt mit der Maus verschieben; Ecken skalieren, Shift = frei statt proportional; Rad = Zoom.
- Aktuelle Ausschnittpositionen und -abmessungen rechts anzeigen; weiße Eckgriffe für die Auswahl.
- Vorschau und Fangfunktion (Snap) unten schaltbar.

## AUSGAENGE
- Nur tatsächlich von SDL erkannte physische Displays, mit Auflösung, Displayname und Status.
- Linke, kontextunabhängige Projektorliste (AN/AUS, Auswahl), keine Mischung mit freier Fassadenanordnung.

## WARPING
- Immer genau einen Projektor bearbeiten, auf einer eigenen Kalibrierfläche.
- Vier unabhängige Eckgriffe transformieren die vollständige Projektion, nicht einzelne Quellen.
- Der vorhandene Undo-/Session-Warp wird weiterverwendet; Reset für den ausgewählten Ausgang.

## Bestand und Grenzen
- Alte freie Medienbearbeitung im O-Fenster über MEDIEN BEARBEITEN weiter verfügbar.
- O bleibt rahmenlos mit eigenem X; bisherige Sessionfelder `V` und `T` bleiben unverändert.
- Keine Änderung an Media-/Physarum-Renderer, LFOs, Plugins oder am privaten Code.
- Erweiterte Canvas-Zuordnung und physische Monitorzuordnung werden nicht mehr im selben Bedienmodus gezeichnet.
- Vollständiger Build/GNOME-Wayland-/Multi-Beamer-Test noch erforderlich; isolierte C++-UI-Tests bestanden.
- Physarums AUTO-Auflösung basiert derzeit weiterhin auf aktiven SDL-Ausgängen und ist noch nicht an das neue freie O-Layout gekoppelt.
