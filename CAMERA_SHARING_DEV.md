# MAPPER 1.3.48 DEV – gemeinsame Kamera

Eine USB-Kamera (`/dev/videoN`) wird via `intervideosink` nur einmal aufgenommen.
Original-Kamera (`QUELLE > KAMERA`) und Blobtracker (`QUELLE > PLUGINS`) lesen via `intervideosrc` denselben Kanal.
Je Quellentyp eigene Pipeline, eigener Appsink, eigene Trigger.

Voraussetzung: `gstreamer1.0-plugins-bad` (intervideo), MJPEG 640x480@30.
Nur für USB-V4L2, NICHT libcamera/CSI.
Fällt die Hardware außerhalb dieses Profils, ist die Camera-Sharing-Pipeline nicht nutzbar.

Nicht getestet: C++-Build und zwei gleichzeitige Live-Ebenen.
Zu beachten: `intervideosink` bietet keine Authentisierung; Channel-Namen gelten nur lokal.
Kamera-Masken-Subsystem (`g_camera`) ist eine eigenständige bisherige Pipeline.
