# MAPPER 1.4.21 BETA

Blobtracker WORM: optionaler Modus mit Laenge und Tempo, Radialmenue und Werkzeuge, Session-Speicherung. Separates Blobtracker 0.6 ZIP lokal installieren. Python noch nicht enthalten.

MAPPER BLOBTRACKER 0.6 BETA — WORM

Installation: MAPPER 1.4.21 BETA, dann dieses ZIP im lokalen Plugin-Manager installieren. MAPPER neu starten. Der Installer kompiliert gstpmblob.cpp auf dem Zielrechner. Alte Blobtracker-Funktionen bleiben erhalten; WORM ist standardmaessig aus.

BLOB > WORM oder Werkzeugfenster > BLOBTRACKER: WORM aktivieren, Laenge (10–1000 Quellpixel) und Tempo (0–1000 Quellpixel/s) einstellen. Standard 120 und 120. Linienfarbe, Breite, Erkennung, Analyseaufloesung, Onion-Skin und Freeze bleiben nutzbar. Freeze haelt den aktuellen Wurm an. Laenge wird auf die tatsaechliche Pfadlaenge begrenzt. Bei 0 Tempo steht der Kopf still, kann aber auf die naechste erkannte Konturposition angepasst werden.

Ein Wurm folgt einer Kontur. Bei Start wird die laengste erkannte Kontur gewaehlt. Bei veraendertem Bild wird die bisherige Kopfposition auf die naechste geeignete Kontur projiziert; wenn kein Pfad mehr in der Naehe ist, wird neu gewaehlt. Offene Canny-Linien koennen als Hin-und-Rueck-Pfad auftreten. Noch kein explizites Verknuepfen von Linien, keine mehreren Wuermer und keine dauerhaften Objekt-IDs. Zeitfortschritt wird auf 250 ms je Bild begrenzt, damit bei Stream-Aussetzern kein grosser Sprung entsteht. Analyse und Bildausgabe laufen weiterhin im GStreamer-Filter; keine neue GPU-Rueckkopie.

Kompatibilitaet: aeltere MAPPER-Versionen koennen das Plugin ohne WORM benutzen. MAPPER 1.4.21 blendet WORM bei alten Plugins aus. Sessionformat Z: drei optionale Werte nach render-quality; alte Sessionzeilen behalten Standardwerte.

Test: C++-Geometrie isoliert geprueft (Bogenlaenge, Richtung, Uebergang ueber Konturende, verschobene/umgekehrte Konturen, offene Linie, leere Konturen). Plugin-Manifest und Paketintegritaet geprueft. Kein vollstaendiger GStreamer/OpenCV-Build in dieser Umgebung (fehlende Entwicklungsheader); Hardware- und UI-Test ausstehend.

Dieses lokale Plugin-ZIP nicht in updates/ auf one.com kopieren. Lokaler nativer Code, nur aus vertrauenswuerdiger Quelle installieren.
