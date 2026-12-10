# 1.4.33 Universal Beta – Depth FX

Basis 1.4.31. Keine Kinect-/RGBD-Hardware-Schnittstelle.
Der neue optionale, separat lokal installierbare Depth-FX-Plugin-Typ
verwendet eine kleine CPU-Renderauflösung, geteilt pro logischer Quelle.
Normale Layer ohne Plugin verarbeiten weiterhin unveränderte Frames.
Die Plugin-API akzeptiert RGBA/I420, liefert RGBA und Status.
Native Quellcode-Installation ohne neue Systembibliotheken; vertrauenspflichtig.

Im Edit-Werkzeugfenster MOPPER > FX > DEPTH FX. Helligkeit oder KI,
PUNKTE / TIEFENBILD / FARBE, Tiefenbereich mit zwei Griffen, invertieren,
Tiefenstärke, X/Y-Drehung, Punktgröße. DEP-Zeile in der v19 Session;
Kohortenänderungen werden über alle zugehörigen Ausgaben propagiert.
Kein Modell im MOPPER-Update. Optionale KI-Aktivierung über das Plugin
mit MiDaS Small ONNX und ONNX Runtime in separater Umgebung; lokale
Berechnung, kein Warten auf Inferenz während des Renderns.
KI-Ausgabe verwendet das zur Tiefenschätzung passende Kamerabild.
Die Tiefenangaben sind relativ (0 bis 100%), nicht metrisch.
Keine neue Abhängigkeit für den normalen MOPPER-Start.
Vorhandene Testbildsprüche bleiben erhalten; einige Zitatparodien ergänzt.

Tests: Plugin kompiliert, native Render-/Range-/I420-Tests bestanden,
ABI & Instanzteilung + KI-IPC mit synthetischem Testworker bestanden,
lokale ZIP-Installation und Laden der Bibliothek geprüft.
Gesamtbuild in dieser Umgebung wegen fehlender SDL/GStreamer/GL
Entwicklungsheader nicht ausführbar. Echtes MiDaS-Modell, Webcam, Pi-5/4
und tatsächliches MOPPER-Fensterlayout noch auf Zielhardware zu testen.
