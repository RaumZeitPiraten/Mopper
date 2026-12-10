# MAPPER 1.3.81 BETA – Compiler-Hotfix

Basierend auf dem signierten 1.3.80 BETA mit O-Menü/Physarum-Bedienung.

- Fehlende SliderField-Enum-Konstanten für Blobtracker und Einflussmaske ergänzt.
- Reihenfolge der SF_INF_* Werte bewusst am Enum-Ende belassen: Vergleiche gegen SF_INF_THRESHOLD invalidieren nur Einflussfelder.
- Keine Änderungen an Plugin-Formaten, Sessions, Updateprotokoll oder Stable-Kanal.

Hinweis: isolierte C++-Tests und Enum-Audit durchgeführt; vollständiger SDL-/GStreamer-Build nicht in dieser Umgebung möglich.
