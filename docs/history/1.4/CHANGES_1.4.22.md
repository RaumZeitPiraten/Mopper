# MAPPER 1.4.22 BETA

Blobtracker WORM NETWORK: COUNT, CONNECT, RANDOM, TAPER, BRANCH, GROW. Pie und Werkzeuge, Session-Speicherung. Separates Blobtracker 0.7 ZIP lokal installieren. Python noch nicht enthalten.

MAPPER BLOBTRACKER 0.7 BETA — WORM NETWORK

Installation: MAPPER 1.4.22 BETA, danach dieses ZIP im lokalen Plugin-Manager installieren und MAPPER neu starten. Der Installer kompiliert den C++-Quellcode auf dem Zielsystem. WORM ist standardmaessig aus. BLOB > WORM > MEHR oder Werkzeugfenster > BLOBTRACKER. Die bisherigen Laenge- und Tempo-Regler bleiben erhalten.

COUNT 1–16: Grundwuermer auf den erkannten Konturen verteilen. Standard 1.
CONNECT 0–100 Quellpixel: Uebergang zur naechsten anderen Kontur im gewaehlten Abstand. Kurze geradlinige Bruecke im Wurmkoerper, nicht ein zusammengefuegtes Konturenbild. 0 deaktiviert absichtliche Wechsel.
RANDOM 0–100: Wahrscheinlichkeit fuer Richtungswechsel, zeitbasiert (bei 100 etwa zwei Wechsel pro Sekunde im Mittel).
TAPER 0–100: nach hinten abnehmende Breite und Deckkraft (auch bei Linienbreite 1 sichtbar).
BRANCH 0–100: Wahrscheinlichkeit, an einer nahen Kontur einen zusaetzlichen Wurm zu erzeugen statt selbst abzubiegen. Bei CONNECT=0 nur sehr nahe Konturen bis 2 Quellpixel; ansonsten nutzt Branch den CONNECT-Abstand (mindestens 2 Pixel). Zweigwuermer leben 4–8 Sekunden, maximal insgesamt zweimal COUNT (32). 0 deaktiviert Branch und entfernt Zweigwuermer.
GROW 0–100: periodisches Wachsen/Schrumpfen, pro Wurm phasenversetzt, Periode ca. 4 Sekunden, bis +/-80 Prozent der Grundlaenge.
Neue Regler ausser COUNT standardmaessig 0. Bei kurzen Konturen ist die Laenge auf den verfuegbaren Pfad begrenzt. Freeze haelt das Bild an. Onion-Skin, Farbe und Linienbreite bleiben erhalten. Tempo und Laenge sind weiterhin auf Quellpixel bezogen, auch bei reduzierter Analyseaufloesung.

Konturen werden weiterhin pro Analyseframe neu erkannt, Wurmpositionen auf benachbarte Konturen abgebildet. Keine dauerhaft verfolgten Objekt-IDs; schnelle Bildwechsel koennen Spruenge verursachen. Bei einem Konturenwechsel wird eine kurze gerade Verbindung gezeichnet, der Kopf wechselt unmittelbar; es gibt keine separate Wegsuche durch freie Flaechen. Es handelt sich nicht um echte topologische Verzweigungserkennung innerhalb derselben Kontur. WORM verwendet bis zu 128 lange Konturen und ein ungefaehres Vertexbudget zur Begrenzung der CPU-Last. Pi: mit COUNT 2–4, Analyse 50%, 15 FPS und CONNECT 10–20 beginnen. Hohe Werte koennen die CPU stark belasten.

Kompatibilitaet: MAPPER 1.4.22 zeigt Zusatzregler nur mit Plugin 0.7. Aeltere Plugins und Sessionzeilen werden weiterhin gelesen. Sessionformat Z erhaelt sechs optionale Ganzzahlen in Reihenfolge COUNT CONNECT RANDOM TAPER BRANCH GROW.

Tests: isolierter C++17-Test der tatsaechlichen Geometrie fuer alle sechs Parameter, bewegte Konturen, kombinierte Effekte und Skala; alte/neue Z-Zeilen getestet. Vollstaendiger GStreamer/OpenCV- und MAPPER-Build nicht ausgefuehrt (fehlende Entwicklungsheader), Kameratest und Pi-Performance offen. Keine Python-Integration in diesem Release.

Lokales natives Plugin-ZIP, nicht nach one.com unter updates/ kopieren. Nur vertrauenswuerdige Plugins installieren.
