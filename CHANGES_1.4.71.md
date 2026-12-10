# MOPPER 1.4.71 – Kopplung im gleichen Hub
- Erstes Gerät per QR oder direkt über seine IP und HUB-PIN koppeln. Danach im selben Browser-Tab und unter derselben Hub-Adresse bleiben.
- Weitere Instanz im Hub-Dropdown auswählen. Auf der Zielinstanz das native REMOTE-QR-Fenster öffnen und den 8-stelligen HUB-PIN in das Formular des bestehenden Hubs eingeben. Nicht den QR-Code des zweiten Geräts mit der Kamera öffnen: die andere Origin besitzt einen eigenen Browser-Kopplungsspeicher. PIN nur 90 Sekunden und einmal verwendbar; bei fünf falschen Versuchen neu öffnen.
- HUB-START wechselt jederzeit zurück zum ursprünglich geöffneten Rechner; die Zeile HUB zeigt dessen Adresse. Bereits mit diesem Hub gekoppelte Ziele bleiben pro ID gespeichert.
- IP und Port ohne geheime Daten in der linken oberen EDIT-Anzeige; RUN/Stealth unverändert. QR weiterhin nur 10 Sekunden sichtbar.
- Der .local-Link verwendet den via DNS-SD aufgelösten Hostnamen der eigenen Instanz, nicht mehr nur den Linux-Hostnamen. Wenn das Netzwerk mDNS blockiert, IP verwenden; dies kann MOPPER nicht erzwingen. Browser-Origin des Einstiegs muss gleich bleiben, die Ziel-IPs/Ports dürfen sich ändern.
- Kein globaler Kopplungsschlüssel, keine automatische Freigabe fremder Instanzen. HTTP im vertrauenswürdigen LAN nutzen, nicht ins öffentliche Internet weiterleiten.
