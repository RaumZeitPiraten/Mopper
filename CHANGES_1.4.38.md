# MOPPER 1.4.38 Universal

- Ordnerauswahl, Bestätigung und Projektmigration außerhalb der SDL-Hauptschleife.
  Die Anwendung verarbeitet während des Dialogs weiterhin Fensterereignisse.
- Werkzeug- und O-Fenster werden vorübergehend ausgeblendet. Bei Abbruch oder
  Fehler erscheinen die zuvor sichtbaren Fenster wieder, PIN bleibt erhalten.
- Während der Projektwahl keine Projektbearbeitung oder automatisches Speichern;
  nach Bestätigung und erfolgreicher Vorbereitung normaler Session-Neustart.
- System-Pizza: PROJEKT > PROJEKTORDNER, neben den Session-Aktionen.
  Werkzeugmenü bleibt unverändert zugänglich.
- Rahmenkorrektur 1.4.37 sowie Projektfunktionen 1.4.36 bleiben erhalten.

Tests: tatsächlicher asynchroner C++-Prozessstart und Polling mit SDL-Stub,
GTK-Dialogablauf mit Testclient, Kopierfunktion, Abbruch, Fehlerfall,
Wiederherstellung der Fenster, Projektwechsel und EDIT-Rahmen.
Kein vollständiger Build oder visueller GNOME/Wayland-Test hier (Dependencies
und Zenity fehlen); Praxistest ausstehend.
