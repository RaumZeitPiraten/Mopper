# MAPPER 1.4.16 BETA

- Native UI: per-monitor scale applied also to O overview, parameter and FX panels, preset menus, hover labels, editor handles, marker pies, HUD, help, progress and QR overlays. Logical drawing and hit coordinates kept aligned; projection geometry unchanged. Existing Ctrl+0 and Ctrl+Plus/Minus override retained.
- IP-CAM: add in EDIT via camera pie or QUELLEN > QUELLEN HINZUFÜGEN > IP-KAMERA. Direct RTSP/RTSPS or HTTP(S) multipart MJPEG stream URLs. Local dialog; URL saved in session in plaintext. Do not include credentials, tokens or sensitive URLs. No automatic discovery, authentication or reconnect in this beta. Existing GStreamer plugins used. Prefer a modest camera substream on Pi.
- Luma key: clamp smoothstep limits to normalized brightness range, preserve fully transparent/opaque endpoints in both key directions. Softness affects luminance transition, not spatial blur. RGB/YUV shader regression passed.
- Python/shared-memory/Syphon input not included in this release.

Tests: GStreamer synthetic HTTP MJPEG stream, URI validation, GNOME scale helper, timeline seek regression, OpenGL 2.1 RGB/YUV luma and Gaussian blur tests. Full native build and physical monitor/RTSP camera test outstanding.
