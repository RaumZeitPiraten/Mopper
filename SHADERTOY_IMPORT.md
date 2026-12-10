# Shadertoy in MAPPER importieren

Rechtsklick > QUELLE > SHADERTOY > Code einfügen (Strg+V) oder
GLSL-Datei wählen. Kopiere auf Shadertoy den **Image**-Pass oder bei
Feedback-Effekten **Buffer A**. Gib der Quelle einen Namen.

Der Import erzeugt eine normale `shader.cfg` + `.glsl` unter
`~/.local/share/mapper/shadertoy/` und fügt sie sofort als Mapping-Ebene
hinzu. Diesen Ordner nicht löschen, wenn das Projekt weiterverwendet wird.

**Kompatibilität:** MAPPERs Shader verwenden GLSL 1.20. Einfache
Shadertoy-Shader mit `mainImage()` werden angepasst; komplexe Shadertoy-
Projekte mit mehreren Buffern, zusätzlichen Texturen, Audio oder moderner
GLSL-Syntax benötigen eine individuelle Portierung. `iChannel0` wird
als Feedback des letzten Frames interpretiert (nicht als Bilddatei).
Die Konvertierung prüft erkennbare Probleme; auch ein importierter Shader
kann bei der GPU-Kompilierung noch scheitern.

**Leistung:** Der Importhelfer läuft nur während des Imports; danach
belastet nur der gewählte Shader selbst die GPU. Bei älteren Rechnern
in der `shader.cfg` zunächst `resolution 640 360` verwenden.

Die Shadertoy-Shader bleiben Werke ihrer jeweiligen Autorinnen/Autoren.
Bitte Lizenz und Namensnennung für Installationen beachten.

**Fehlerdiagnose ab v1.3.8:** Wenn der Shader nicht geladen wird, zeigt MAPPER die GLSL-Compilerfehlermeldung an und schreibt sie nach `~/.cache/mapper/shader-error.log`. Zum Melden eines Fehlers bitte dieses Protokoll und die generierte `shadertoy.glsl` beifuegen.

**Common-Unterstuetzung ab v1.3.8:** Wenn Buffer A bekannte fehlende
Hilfsfunktionen nutzt, fragt der Importer automatisch nach dem Code aus
Shadertoys Reiter `Common`. Bitte den vollstaendigen Common-Code einfuegen.
Er wird vor dem Buffer-A-Code eingebaut. Ohne Common wird mit konkreter
Fehlermeldung abgebrochen. Bei unbekannten Helfern kann weiterhin eine
Compilerfehlermeldung auftreten; das allein behebt nicht jeden Multi-Pass-Shader.

Kommandozeilentest: `python3 shadertoy_import.py --convert-file BufferA.glsl
--common-file Common.glsl --name TestShader`
