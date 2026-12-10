# MAPPER 1.3.65 BETA – Build-Hotfix

- Fehlende Vorwaertsdeklarationen `tool_drag_update(Window&, float)` und `influences_changed()` vor dem ersten Aufruf hinzugefuegt.
- Behoben werden zwei C++-Kompilierfehler aus 1.3.64 beim Bau der neuen MAPPER/SYSTEM-Bedienoberflaeche.
- Keine Aenderung an Layer-Daten, Menue-Layout oder Bedienelementen.
- Die beiden `system()`-Hinweise sind Compilerwarnungen, keine Ursache fuer den Build-Abbruch.

Test: Quellenstruktur und isolierter Prototypen-C++-Test geprueft. Vollstaendiger Zielsystem-Build hier wegen fehlender SDL/GStreamer-Entwicklungsheader nicht durchfuehrbar.
