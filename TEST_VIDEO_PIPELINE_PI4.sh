#!/usr/bin/env bash
# Standalone GStreamer check, NOT the custom MAPPER uridecodebin pipeline.
set -euo pipefail
if [ "$#" -ne 1 ]; then
  echo 'Aufruf: bash TEST_VIDEO_PIPELINE_PI4.sh /pfad/zum/video.mp4' >&2
  exit 2
fi
file="$(realpath "$1")"
uri="$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).as_uri())' "$file")"
echo "GStreamer-Wiedergabetest: $file"
echo 'playbin verbindet Video/Audio automatisch; dies prueft nur Decoder/Datei, nicht MAPPER-Looping.'
set +e
timeout --signal=INT 30s gst-launch-1.0 -e playbin \
  uri="$uri" video-sink=fakesink audio-sink=fakesink
code=$?
set -e
if [ "$code" -eq 124 ]; then echo 'Abbruch nach 30s (Timeout; Datei eventuell laenger).'; exit 0; fi
exit "$code"
