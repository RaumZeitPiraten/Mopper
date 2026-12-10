MOPPER DEPTH FX 0.2.0 BETA
==========================
MOPPER 1.4.34 Universal + dieses Plugin-ZIP installieren. MOPPER neu starten.
Die alte Depth 0.1.0 wird beim Plugin-Install gezielt ersetzt.
FX -> DEPTH FX im Pie oder im Werkzeugfenster oeffnen und AN schalten.

Tiefenquelle HELLIGKEIT: Schwarz = hinten (0%), Weiss = vorne (100%).
KI: relative, geschaetzte Tiefe aus RGB-Bild, nicht physisch in Metern.
TIEFENBEREICH: zwei Griffe, 0–100%, ausserhalb transparent.
TIEFE UMKEHREN invertiert die Tiefenrichtung.
PUNKTE: dichtere Punktwolke, geglaettete Punktkanten.
FLAECHE: zusammenhaengende texturierte 3D-Oberflaeche. Kann bei starken
Tiefenspruengen / Verdeckung Luecken enthalten. Empfehlung fuer hohe Bildqualitaet.
TIEFENBILD: Graustufen; FARBE: Originalfarben mit Tiefenmaske.
GLAETTUNG wirkt nur auf die Tiefenkarte, nicht auf die Originalfarben.
QUALITAET: AUTO (ARM: max. 480, x86: max. 960), 480 / 720 / 1080.
Werte beziehen sich auf die lange Bildkante. Die Originalaufloesung ist
die obere Grenze; keine kuenstliche Hochskalierung vor der Verarbeitung.
CPU-Renderer mit adaptivem Aktualisierungsintervall. Auf Pi 5 zuerst AUTO.
KI berechnet weiterhin 256x256-Tiefe und skaliert sie auf die Bildaufloesung.

KI-INSTALLATION
================
Im FX-Dialog auf KI INSTALLIEREN klicken. MOPPER zeigt den Befehl,
kann ihn kopieren oder nach Zustimmung im Hintergrund ausfuehren.
Falls du lieber das Terminal nutzt:
  bash "${XDG_DATA_HOME:-$HOME/.local/share}/mapper/plugins/depth/KI_Aktivieren.sh"
Bei fehlenden Systemkomponenten: sudo apt install python3-venv curl
MOPPER selbst benoetigt keine Administratorrechte fuer diese Installation.
Internet nur fuer Setup (ONNX Runtime, NumPy, MiDaS Small Modell).
Log: ${XDG_DATA_HOME:-$HOME/.local/share}/mapper/depth-ai/install.log
Es folgt ein Inferenztest; nur bei Erfolg wird die Installation als fertig gemeldet.
Das Modell liegt separat unter mapper/depth-ai und bleibt bei Pluginupdates erhalten.
Keine Internetverbindung beim Betrieb. Keine Kamerabilder gespeichert oder gesendet.
MiDaS Quelle: https://github.com/isl-org/MiDaS
ONNX-Modell: https://github.com/isl-org/MiDaS/releases/download/v2_1/model-small.onnx
Das Modell ist nicht im ZIP enthalten.
Die KI verwendet die Farbe des passenden Eingabebildes zur Tiefenkarte.
KI ist szenenrelativ und kann flackern; Aktualisierungsrate hardwareabhaengig.
Keine Tiefenkamera erforderlich.

TESTSTAND
==========
Native Kompilierung, Punkt-/Flaechenrenderer, Range, I420, mehrere
Aufloesungen, Host-ABI und Hintergrundprozess mit Testdaten geprueft.
Echte Webcam, Modellinferenz, ARM-Leistung und MOPPER-Gesamtbuild
auf Zielhardware testen. Alte Host-ABI 1 bleibt erhalten; ohne optionale
Qualitaets-Schnittstelle bleibt die alte Aufloesungsgrenze 384 bestehen.
