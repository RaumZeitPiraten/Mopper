# MAPPER 1.3.79 BETA – Build-Hotfix

Basis: MAPPER 1.3.78 FULL/LITE. Das private Physarum-Plugin 1.0.2 bleibt unveraendert.

Behoben: C++-Namenskonflikt in `draw_timeline_shell(Window&)`.
`const int count` (Anzahl der Hauptreiter) heisst nun `tabCount`;
`char count[48]` (Quellenlisten-Status) heisst nun `sourceCountLabel`.
Beide `std::snprintf()`-Aufrufe und der `ui_section_header()`-Parameter
verwenden den korrekten Textpuffer.

Keine funktionalen Aenderungen am Plugin-, Video- oder Rendercode.
FULL/LITE C++-Dateien sind identisch. Vollstaendiger Build auf Zielsystem steht aus.
