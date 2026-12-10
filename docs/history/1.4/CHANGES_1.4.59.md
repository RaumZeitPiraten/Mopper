# MOPPER 1.4.59 Universal Beta

- ESP-NOW-Anzeige im Edit-Modus: RX und TX zeigen jeweils die zuletzt registrierte ID gross und dauerhaft an. Unter der ID steht die Function-ID bzw. der Legacy-Wert/Sendestatus. Kurzes Aufleuchten bei neuer Aktivität. Auch bei einer vollen Verlaufsliste bleibt die letzte ID der anderen Richtung sichtbar.
- Darunter stehen wie zuvor die Zähler und bis zu fünf Verlaufsereignisse. Bei kleinen Fenstern wird die Zahl der Verlaufszeilen reduziert.
- WAIT = Warteschlange, USB = an seriellen Anschluss geschrieben, QUEUE = Legacy-Bridge bestätigt Warteschlange, ERR = Fehler. USB bedeutet nicht, dass die Gegenstelle das Funkpaket empfangen hat.
- Unverändert: MeshLINK-Protokoll, Routing, ID-Filter, Remote-Funktionen und Sessionformat.
- Tests: Traffic-Modell, echte HUD-Funktion mit Renderer-Shim, serieller PTY-Test. Native GUI und Hardware vor Ort prüfen.
