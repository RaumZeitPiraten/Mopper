# MOPPER 1.4.55 – Stream
- Tab CANVAS heißt STREAM; interne IDs bleiben unverändert.
- LAMPE im Vollbildmenü kurz tippen = Lampenmodus; Finger halten und nach links/rechts ziehen = Lichtkegel kleiner/größer. Menü bleibt während des Ziehens offen und schließt bei Loslassen. Bestehende Lichtgrößenbegrenzung und Übertragungsbefehle bleiben unverändert. Kein unbeschränkter Befehlsrückstau.
- Vollbild startet automatisch in Quer- oder Hochformat entsprechend dem Seitenverhältnis des gewählten Streams (ein Monitor oder die Gesamtausgabe). Quadratische Streams behalten die aktuelle Ausrichtung. FORMAT im Eckmenü wechselt manuell zwischen HOCH und QUER; beim nächsten Vollbildstart gilt wieder AUTO.
- Native Ausrichtungssperre wird, sofern möglich, verwendet. Sonst dreht der Browser die Vollbildfläche samt Menü per CSS; Zeigerpositionen, Gesten, Pan und horizontale Lampengrößenbewegung werden entsprechend umgerechnet.
- Browser-/Touch-Hardwaretest ausstehend; DOM- und Transport-Harness, Preview-HTTP und WS-Tests geprüft. Keine Änderungen an nativer Projektion oder Netzwerkprotokoll.
