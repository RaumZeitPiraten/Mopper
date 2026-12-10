# Deklarative Blobtracker-Parameter – API 1 (MAPPER 1.4.23)

Das lokale Blobtracker-ZIP enthält wie bisher `gstpmblob.cpp`, `manifest.json` und optional `README.txt`. Der Installer kompiliert den Filter aus dem ZIP. Mit `"controls_api": 1` und `"controls": [...]` erzeugt er zusätzlich die interne Datei `controls.v1`. Neustart von MAPPER erforderlich. Ohne Opt-in bleibt das bisherige statische UI für ältere Plugins aktiv.

Jede Control-ID entspricht einer beschreibbaren, eigenen GObject-Property des Filters `pmblob`. Beispiel:

```json
{"id":"worm-count","label":"COUNT","group":"WORM+","type":"int","min":1,"max":16,"default":1}
```

Typen: `int`, `float` (optional `step`, Standard .01), `bool` (default true/false), `choice` (values: Liste von 2–12 Namen, default: Index ab 0). `unit` optional. IDs bestehen aus Kleinbuchstaben, Zahlen, Bindestrichen, beginnen mit einem Buchstaben, maximal 48 Zeichen. Maximal 8 Gruppen mit je 7 Controls; Reihenfolge im Manifest bestimmt die Anzeige. Gruppen in der Pie sind eigenständige Untermenüs; in Werkzeugen Abschnittstitel. Choice als beschrifteter Stufenregler in der nativen UI und Segmentauswahl im Browser.

Neue Property im Plugin definieren (Getter/Setter + GParamSpec), Manifest ergänzen, Prüfsummen aktualisieren, neues ZIP installieren, MAPPER neu starten. Kein MAPPER-Build für neue deklarierte Parameter nötig. Weder beliebige native Plugin-Typen noch Python oder automatische LFO-/Trigger-Bindung sind in dieser ersten API enthalten. Die GStreamer-Filterpipeline bleibt Blobtracker-spezifisch. WORM-Gruppen bleiben auch bei WORM AUS erreichbar.

Session: `BP <property-id> <value>` speichert Werte unabhängig von Position und Reihenfolge. Die alte Z-Zeile bleibt als Migration/Fallback; BP hat Vorrang. Unbekannte gespeicherte IDs bleiben erhalten. Die Defaults gelten für neue Quellen. Änderungen werden mit anderen Ausgaben derselben Quelle synchronisiert. Unpassende oder nicht beschreibbare GObject-Properties werden ignoriert. Keine UI-Metadaten als Shell-Kommandos ausführen.

Tests: `python3 tests/test_plugin_controls.py /pfad/Blobtracker.zip`; `g++ -std=c++17 tests/test_plugin_controls.cpp -o /tmp/test-controls` und Aufruf mit einer vom Installer erzeugten controls.v1. Vollständiger Build und Hardwaretest erforderlich.
