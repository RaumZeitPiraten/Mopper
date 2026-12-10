# MAPPER 1.3.24 Beta – Öffentliche Version

MAPPER der RaumZeitPiraten. Dieses Paket enthaelt die Raspberry-Pi-4-LITE-Testversion.

Hinweise zum aktuellen Videostart-Test: `PI4_VIDEO_TEST_1.3.25.md`.

Installation: `bash install.sh`; danach Updates über SYSTEM → UPDATE.

**Öffentlich:** nur Demo-Quellen und die allgemeinen Mapping-Funktionen. Kein Physarum-Code.

**Private Plugin-Version:** signiertes Offline-Paket separat beziehen und mit
SYSTEM → PLUGIN → INSTALLIEREN einspielen. Danach QUELLE → PLUGIN für Presets.
Erneutes Importieren eines neueren signierten Pakets ist ein Plugin-Update.
Der Plugin-Pfad liegt außerhalb der MAPPER-Release-Ordner unter
`~/.local/share/mapper/private-plugins/`; MAPPER-Updates löschen ihn nicht.

**Sessions:** bleiben wie in 1.3.9 erhalten. Vor dem ersten Umstieg auf die
öffentliche Version das private Plugin einspielen oder Sessions sichern.
Wenn eine Session ohne Physarum-Plugin geladen wird, blockiert MAPPER das
Speichern, damit die fehlende Ebene nicht dauerhaft verloren geht.

Die private ZIP niemals auf dem öffentlichen Webserver hochladen.
Vor dem öffentlichen Start unbedingt ALTE FULL-Downloads und ältere FULL-Quellcodeupdates
mit Physarum aus dem Webspace entfernen.


### FX → BLUR (1.3.12)

- STAERKE: 0=aus, 1=starker Weichzeichner.
- START: Sekunden von UNSCHARF zu SCHARF nach Videobeginn. 0=kein Start-Effekt.
- ENDE: Sekunden von SCHARF zu UNSCHARF vor Videoende. 0=kein End-Effekt.
- Bei START=ENDE=0 bleibt die eingestellte Staerke konstant aktiv.
- Zeitlicher Verlauf bei Video und getriggerten Fotos/Kameras mit Anzeigedauer.
- Bei Dauer-Livekamera ohne zeitliche Begrenzung konstanter Blur.
- 13-Textur-Taps nur wenn effektiver Blur > 0. Die Wirkung liegt auf jeder Ebene einzeln.
- Globaler Postprocess-Blur fuer alle Ebenen ist derzeit nicht implementiert.

### FX > BLUR (v1.3.12) – weichere Darstellung

- 13 gewichtete GPU-Abtastungen in drei konzentrischen Bereichen (statt 9).
- Weicher, gaussian-aehnlicher Unschärfeverlauf ohne separaten Renderpass.
- START / ENDE nutzen weiches Ease-In/Ease-Out ohne harte Geschwindigkeitsspruenge.
- Die vorhandenen Slider und Session-Daten bleiben unveraendert.
- Bei STAERKE=0 keine zusaetzlichen Texturabtastungen.
- Aktiver Blur kostet mehr GPU-Zeit als zuvor (13 statt 9 Abtastungen).

### FX → LUMA (1.3.13)

- AUS: Luma Key deaktiviert (Voreinstellung; bisherige Sessions bleiben unveraendert).
- SCHWARZ: Dunkle Bildanteile werden transparent; helle bleiben sichtbar.
- WEISS: Helle Bildanteile werden transparent; dunkle bleiben sichtbar.
- REGLER → SCHWELLE: Helligkeitsgrenze (0..1, Standard 0.20).
- REGLER → WEICHHEIT: Uebergangszone (0..0.5, Standard 0.06).
- Der Key wirkt pro Ebene, kombiniert mit der vorhandenen Alpha-, Fade- und Maskenlogik.
- BLEND NORMAL ist empfohlen. Im LUMA-Modus werden MULTIPLY/SCREEN fuer korrekte
  Transparenz beim Rendern automatisch als NORMAL gezeichnet. ADD bleibt ADD.
- Keine zusaetzlichen Texturabtastungen und kein separater Renderpass.
- Mit Fade, Video, Kamera, Bild und Code-Shader als Quellen nutzbar.

### FX > LUMA: Doppelring (v1.3.14)

- FX > LUMA > SCHWARZ / WEISS aktiviert Key und oeffnet DIREKT zwei Regler.
- Aeusserer Ring: SCHWELLE (0..1); innerer Ring: WEICHHEIT (0..0.5).
- Zentrum: Zurueck zum Luma-Menue. Rechte Maustaste: Menue schliessen.
- FX > LUMA > PEGEL: aeusserer Ring WEISSPUNKT, innerer Ring SCHWARZPUNKT.
  Beispiel grauer Hintergrund: Schwarzpunkt etwas ueber den Hintergrundwert ziehen.
- Weisspunkt muss min. 0.02 ueber Schwarzpunkt liegen.
- Die Pegel veraendern ausschliesslich die Luma-Matte, NICHT den Original-Farbwert.
- GLSL berechnet das im bestehenden Pass ohne weitere Texturzugriffe.
- Sessionformat weiterhin lesbar fuer 1.3.13 (alte Key-Werte werden uebernommen).

### Aktive Pie-Menue-Eintraege (v1.3.14)

- Blaue Segmente zeigen die wirklich aktiven Einstellungen der gewaehlten Ebene.
- FX wird blau, sobald ein sichtbarer FX-Effekt aktiv ist; z.B. LUMA, BLUR oder INVERT.
- LUMA zeigt SCHWARZ/WEISS/AUS; BLEND zeigt die ausgewaehlte Mischmethode.
- TRIGGER zeigt MIC oder ESP; PLAY/LAYER zeigen aktive Schalter/Zeiteinstellungen.
- Tuerkis bleibt ausschliesslich die momentane Mausauswahl.
- Die Anzeige nutzt die vorhandenen Layerwerte und benoetigt kein GPU-Rendering.

### Editor Uebersicht (v1.3.15)

- Nur die ausgewaehlte Ebene hat die bekannten Eckpunkte, Maskengriff und Vollformat-Knopf.
- Nicht ausgewaehlte Ebenen: sehr duenne, schwach sichtbare Rahmen ohne Klickfallen an unsichtbaren Griffen.
- Zum Bearbeiten einer anderen Ebene in deren Bildflaeche klicken.
- Den M-Griff wie bisher in das Bild ziehen (Rand/Rundung). Beim LOSLASSEN
  oeffnet sich sofort der zweifache Pie-Regler: AUSSEN = RAND, INNEN = WEICHE.
  Die Randweichheit ist dadurch ohne Shift einstellbar. Mit Rechtsklick schliessen.
- TRIGGER > MIC aktiviert das Mikrofon und fuehrt DIREKT zum Schwellwert.
  Der cyanfarbene Live-Pegelring beginnt mit dem Schwellwert-Ring an derselben
  Position (ca. 7 Uhr) und verwendet denselben Wertebereich von 0.01..0.30.
- PLAY > FADE IN/OUT: jetzt ebenfalls zwei konzentrische Ringe (aussen IN, innen OUT).
- Keine neuen Shader-/GPU-Berechnungen. Die neuen Maskenwerte sind die schon
  vorhandenen Session-Felder, somit bleibt das Sessionformat kompatibel.
