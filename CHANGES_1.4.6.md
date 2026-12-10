# MAPPER 1.4.6 BETA – Texturring GL-Kompatibilitaet

- 1.4.5 hat Ringbetrieb auf Desktop GL >= 3.2 begrenzt. GL_ARB_sync bietet dieselben Funktionen auch bei aelterer GL-Versionsmeldung. 1.4.6 erkennt beides, erfordert weiterhin die drei Sync-Funktionspointer und einen einzelnen aktiven Ausgabekontext.
- Kein erzwungener GL-Versionswechsel. Keine GLES-Umstellung. Mehrkontext-Sicherheitsgrenze, Fence-Fallback und Standard-Einzelpuffer bleiben bestehen.
- [Video-GL] zeigt GL-Version, Renderer, ARB_sync, Sync-Funktionspointer und API-Unterstuetzung. [Video-Puffer] zeigt den Sperrgrund oder OK. Wechsel >0 belegt echte Ringnutzung.
- Startphase aus den A/B/C-Tests ausschliessen; tatsächliche Render-FPS aus [Video-Intervall] verwenden. B=2, C=3; dieselbe Session mit elf Videos und Fensteraufloesung wie zuvor. Erst die Aktivierung kontrollieren, dann 60 s messen.
- C++-Test der Capability-Entscheidung und Ringtest erfolgreich; SDL/OpenGL Mesa llvmpipe mit GL 2.1 + GL_ARB_sync: 89 Wechsel je Modus, exakte Y/U/V-Readbacks und Resize. Kein Pi-Hardwaretest oder vollstaendiger MAPPER-Build.
