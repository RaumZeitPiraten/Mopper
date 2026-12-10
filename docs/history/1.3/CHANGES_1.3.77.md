# MAPPER 1.3.77 BETA – Mauszeiger und Online-Plugins

Basis: 1.3.76 (enthaelt bereits Online-Plugin-Installer und sichtbare Blobtracker-Qualitaetsbuttons).

- SYSTEM > SONSTIGES: RUN-LICHTPUNKT-GROESSE (12–240 px), EDIT-FADENKREUZ-STRICHDICKE (1–12 px).
- Settings sind global in `~/.config/mapper/cursor-settings` bzw. `XDG_CONFIG_HOME/mapper/cursor-settings` gespeichert, nicht in der Session.
- RUN: Weiss mit radial weich auslaufendem Rand, besonders bei grosser Punktgroesse. Erscheint nur bei Mausbewegung, nach 850 ms vollstaendig ausgeblendet. Scrollrad vergroessert/verkleinert den Radius, wenn kein anderes Werkzeug das Rad verwendet.
- EDIT: Bisheriges tuerkises Fadenkreuz mit anpassbarer Strichdicke der langen Linien und Mittelmarke; per 2D-Rechtecke fuer GL-Treiber mit begrenzter Linienbreite.
- Bildschirm-Effekt nur als ~600–1200 2D-Vertices waehrend Bewegung, keine weitere Medienanalyse, Speicher- oder GPU-Texturkopie.
- Online: SYSTEM > PLUGINS > ONLINE LADEN, einfaches index.php auf HTTPS Webspace (Server-ZIP separat). Passwort wird nicht gespeichert.
- Blobtracker-Ausgabequalitaet SCHNELL | NORMAL | FEIN direkt in FX bei aktivem Blob-FX.

Vollstaendiger SDL-/GStreamer-Build sowie Hardwaretests sind in dieser Umgebung nicht moeglich; isolierte Unit-/Integrationspruefungen und Release-Signaturen siehe Testreport.
