# MAPPER 1.3.72 BETA – Kreiszeitleiste im Pie-Menü

Ausgangsbasis sind die vom Benutzer hochgeladenen ZIPs 1.3.71 FULL und LITE.
Die bisherigen Verbesserungen, insbesondere Mipmap-Blur und neue Fonts,
bleiben vollständig erhalten.

## FX → BLUR
- Zeitring 7 Uhr → 5 Uhr (300° im Uhrzeigersinn), unten 60° freier Sektor.
- START- und ENDE-Griffe liegen an der Außenseite. Die Zeiten laufen auf
  **derselben Clipzeitleiste**; START und ENDE sind Blur-Dauern, keine
  frei erfundenen neuen Prozentwerte.
- Gefüllte Kreisbögen zeigen die beiden Blur-Phasen; 0s steht direkt am
  jeweiligen Ende des Rings, eine unberührte Mitte bleibt dunkel.
- Der Effekt steuert unmittelbar `blurStart`, `blurEnd`, `blurStrength`.
  Positive Blur-Zeiten aktivieren 100 % Maximalblur, beide 0 deaktivieren.
- AUS im freien unteren 60°-Segment deaktiviert und setzt beide Zeiten auf 0.
- Bei Trigger-/Endlosquellen wird die Trigger-Playtime bzw. eine 10s-
  Vorschauzeitachse verwendet; tatsächliches Blur-Verhalten folgt der
  bereits vorhandenen `layer_blur_amount`-Logik.

## FX → FADE
- Direkt im FX-Pie-Menü erreichbar, auch wenn das alte PLAY-Menü verborgen bleibt.
- Verwendet dieselbe Kreiszeitleiste für `fadeIn` / `fadeOut`.
- Weiße Griffe, identische Bedienung, AUS setzt beide Fade-Zeiten zurück.

## Bedienung / Performance
- Klick auf Greifer: auswählen; Maus bewegen: Zeit setzen.
- Keine Sprünge über die Ringlücke; die beiden Griffe kreuzen sich nicht.
- Keine Änderungen an Session-Format, Plugin-ABI, Medienpipeline oder
  Shadern. Ausschließlich zusätzliche 2D-Geometrie während offener Pie-Menüs.
- Alter Playtime-Ring und lineare Timeline bleiben unangetastet.

## Teststatus
- Isolierte C++-Tests der Kreisgeometrie/7-/5-Uhr-Positionen und Ringlücke.
- Vollständiger SDL/GStreamer-Build und Test am Projektor/Pi noch offen.
