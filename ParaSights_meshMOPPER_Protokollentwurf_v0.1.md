# ParaSights – meshMOPPER-Protokoll
Entwurf v0.1 · 02.12.2026 · Grundlage: MOPPER 1.4.56, meshLINK Schritt 15

## 1. FunctionIDs

Vorgeschlagene Reservierung im ParaSights-Mesh: FN70–89. Abgleich mit den anderen Mesh-Geräten vor der Implementierung. TX/RX stets aus Sicht der jeweiligen MOPPER-Instanz.

| MOPPER | TX: Ereignisse / Antworten | RX: gezielte Befehle |
|---:|---:|---:|
| 1 | 70 | 71 |
| 2 | 72 | 73 |
| 3 | 74 | 75 |
| 4 | 76 | 77 |
| 5 | 78 | 79 |
| 6 | 80 | 81 |
| 7 | 82 | 83 |
| 8 | 84 | 85 |
| 9 | 86 | 87 |
| 10 | 88 | 89 |

Für Instanz n (1–10): TX = 70 + 2 × (n−1), RX = TX + 1.

## 2. Paketformat

Unverändert acht Bytes:

`triggerID,functionID,val1,val2,val3,val4,val5,val6`

USB: 115200 baud, CSV mit LF zum D1; acht Feldzeilen vom D1. Die vorhandene meshLINK-Firmware muss für das Routing nicht verändert werden. ESP-NOW bleibt Broadcast; die Adressierung geschieht logisch über die functionID.

## 3. Trigger und Ereignisse

- triggerID 1–30: Trigger wie bisher.
- val1 = 0: lokal eingestelltes Fade; 1–255: optionaler Fade-Override bei MOPPER-FN.
- val2–6 zunächst 0 / reserviert bei MOPPER-FN.
- FN0: globaler Trigger für kompatible Mesh-Geräte; keine MOPPER-spezifische Adressierung.
- FN50–52: MIC-Trigger mit ID 1–30; bestehende MIC-Feldsemantik beibehalten, nicht als MOPPER-Fade auslegen. MIC-Status mit ID 0 ist kein Trigger.
- Gerade FN: Ereignis der zugeordneten Instanz, optional von anderen MOPPERn abonniert.
- Ungerade FN: gezielter Trigger für genau die zugeordnete Instanz.

Beispiele (CSV):
- `7,70,0,0,0,0,0,0` — MOPPER 1 meldet Ereignis 7.
- `7,73,0,0,0,0,0,0` — starte Trigger 7 ausschließlich auf MOPPER 2.
- `7,0,0,0,0,0,0,0` — globaler Trigger 7.

## 4. Einstellungen und Bedienung (vorgeschlagen)

SYSTEM → ESP-NOW:
- Instanznummer 1–10, gerätebezogen gespeichert (nicht Teil einer Session). An jedem Rechner eine eindeutige Nummer einstellen.
- Eigene TX-/RX-FN automatisch anzeigen.
- Globale FN0-Trigger empfangen: AN (Vorgabe).
- MIC-Trigger empfangen: AN (Vorgabe).
- Ereignisse anderer MOPPER empfangen: AUS (Vorgabe), später gezielte Auswahl der Sender.
- Eigene TX-FN nicht als eingehenden Trigger akzeptieren.
- Timeline-, FFT- und manuelle Marker erhalten später eine Sendemöglichkeit: eigenes Ereignis, global oder gezielt MOPPER 1–10.
- Editor-Traffic zeigt ID und FN, USB-Sendestatus bleibt von Funkzustellung getrennt.

## 5. Spätere Steuer-/Statusbefehle

Vorschlag: triggerID 0 ausschließlich innerhalb der MOPPER-FN für Steuerung bzw. Status reservieren. Ungerade FN adressiert einen Befehl, gerade FN meldet einen Status oder eine Antwort. val1 kann als Befehlscode dienen; val2–6 als Argumente, z. B. für Start/Stopp, Pause, Helligkeit, Quellensteuerung oder Statusabfrage. Konkrete Codes und stabile Quellenadressierung erst bei Umsetzung festlegen.

Keine Steuerbefehle mit gefährlichen Nebenwirkungen in diesem ersten Schritt. Keine automatische Funkquittung durch meshLINK; anwendungsspezifische Rückmeldungen wären später separat definierbar.

## 6. Rückkopplungen und Migration

- Eingehende Trigger nicht automatisch zurück ins Mesh senden.
- Eigene Ereignisse nicht als Empfangstrigger verarbeiten.
- Zeitlich ausgelöste Folgeereignisse bleiben möglich. Bewusste Triggerketten zwischen Instanzen können zyklisch werden; vor Live-Einsatz testen.
- 1.4.56 akzeptiert FN70 als Trigger ohne Instanztrennung. Diese Semantik muss bei Einführung bewusst migriert werden. In gemischten Installationen kann ein älteres MOPPER auf FN70 reagieren.
- Erst nach Festlegung der Rollen und Aktualisierung aller beteiligten MOPPER die individuellen FNs produktiv verwenden. FN0 bleibt interoperabel.

## 7. Abnahmetest für spätere Implementierung

Drei MOPPER mit eindeutigen Instanzen 1–3; FN71/73/75 jeweils nur am richtigen Ziel; FN0 und MIC wie konfiguriert; eigene TX-FN ignorieren; andere gerade FN nur bei Abonnement; Einstellungen nach Neustart unverändert; keine unbeabsichtigte Echo-Schleife; D1-Neuverbindung und physische ESP-NOW-Übertragung prüfen.

Status: **Entwurf**, noch keine Änderung an MOPPER 1.4.56 oder meshLINK.
