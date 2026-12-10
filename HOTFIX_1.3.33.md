# MAPPER 1.3.33 – Compile-Hotfix

Behebt den C++-Kompilierfehler in `pie_execute(Window&, PieAction)`: Bei der Pie-Menuegroesse wurde eine nicht definierte Variable `action` verwendet. Der Parameter heisst `a`.

Ausschliesslich diese Zeile korrigiert; keine weiteren Aenderungen an Video, Fades, Kameras oder Shadern.

MAPPER 1.3.32 konnte aufgrund dieses Fehlers nicht erfolgreich kompiliert werden.
