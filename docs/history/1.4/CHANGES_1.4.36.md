# MOPPER 1.4.36 Universal

## Projektordner
Werkzeuge > SYSTEM > SESSION / PROJEKT > PROJEKTORDNER (auch im SYSTEM-Pie).
Im EDIT-Modus, nach Abschluss laufender Uploads und Abschalten von REMOTE,
einen leeren oder bereits eingerichteten Projektordner auswählen. Ein leerer
Ordner kann neu begonnen oder mit einer Kopie des bisherigen Projekts
befüllt werden. MOPPER startet anschließend mit dem ausgewählten Projekt.
Die Auswahl bleibt nach Neustarts erhalten.

Standard: ~/.local/share/mapper (bzw. XDG_DATA_HOME/mapper).
In gewählten Projekten liegen die Session-Dateien, Masken und Backups in
sessions/, Handy-Uploads in remote-uploads/, neue Proxys in media-proxies/.
Die aktive Session wird projektbezogen gespeichert; Programm, Plugins,
KI-Modelle und globale Einstellungen bleiben getrennt.
Die Option BESTAND KOPIEREN übernimmt auch ältere Upload- und Proxy-Verzeichnisse
aus dem Standardprojekt und passt verwaltete Dateiverweise an. Vorhandene
Originale bleiben vollständig erhalten. Lokale Originalmedien außerhalb des
verwalteten Projektbestandes werden nicht kopiert oder verschoben.
Die Ordnerauswahl kopiert nur in leere Ordner; fehlende externe Projektlaufwerke
lösen einen Fehler aus statt unbemerkt eine neue Session anzulegen.
Für das Umziehen eines Projekts die Kopierfunktion verwenden; bloßes Verschieben
per Dateimanager passt absolute Medienpfade nicht an.

## Handyimport
Mehrfachauswahl von Dateien, sequenzieller Upload mit Fortschritt und Bestätigung
des nativen Imports vor der nächsten Datei. Atomare Veröffentlichung vollständig
empfangener Dateien; native Warteschlange mit Abstand zwischen Importen und
Deduplizierung. Vermeidet gleichzeitige Decoderinitialisierung durch den Import.
Die genaue Ursache des gemeldeten Absturzes ist ohne Log nicht bestätigt.
Falls er weiter auftritt:
bash ~/.local/share/mapper/run.sh 2>&1 | tee ~/mopper-import.log

## FPS-Limit
Werkzeuge > SYSTEM > SYSTEM / START: AUTO (30 auf ARM einschließlich Raspberry
Pi 4/5, 60 auf x86), 30, 60, OFF; dauerhaft gespeichert. CLI --max-fps bleibt.
Die Begrenzung betrifft die Host-Renderloop, nicht die native Videodekodierung
oder die eigenständige GPU-Simulation. Sie reduziert unnötige Renderlast, kann
aber einen Decoderengpass unterhalb der gewählten FPS nicht beheben.

## Verifikation
Projektkopie einschließlich älterer Medien, Sessions, Masken und Proxyverweise;
Projektwechsel-/FPS-Einstellungen im C++-Test; native Remote-Import-Warteschlange;
realer lokaler HTTP-Upload; Proxy-Tests und FFmpeg-Konvertierung mit Projektziel;
Python- und JavaScript-Syntaxprüfung. Kein vollständiger SDL/GStreamer-Build
in der Entwicklungsumgebung möglich (Entwicklungsbibliotheken fehlen).
Raspberry-Pi-Praxistest ausstehend.
