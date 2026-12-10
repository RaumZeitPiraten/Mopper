# MAPPER 1.3.99 BETA – REMOTE System, MIC Pegel, Projektor-Kantenmaske

- MIC-trigger editing displays real RMS microphone level next to the threshold; the mic monitor opens only while its trigger panel is visible and closes on REMOTE deactivation.
- SYSTEM shows installed version, live outputs, sources and FPS; native autostart toggle; shutdown duration (0–600 minutes) with remaining countdown; EDIT-only session save.
- Each physical output can optionally feather LEFT / RIGHT / TOP / BOTTOM independently (0–35% of output dimensions), *after* all layers have been composited; stays fixed while media move/rotate.
- Edge mask settings persist in the existing v19 session format as an additional E line after the viewport's V line. Earlier sessions load with masks disabled.
- Test pattern also renders with edge mask to aid alignment. Media masks remain independent.
- Local HTTP commands validated in Python and C++ layers. No cloud services.
- C++ full build and testing with real projectors still required; source update BETA.
