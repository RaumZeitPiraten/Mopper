# Changelog

## 1.4.87

- Accept authenticated setPi ID 252 FN80/81 shutdown requests from the existing meshLINK serial reader. Share the persistent meshPi replay database and save the session before shutdown.
- Add a midtone adjustment with a soft luminance window and neutral default for existing sessions.
- Share the still-frame search with the Remote timeline and reset individual image and plugin sliders by tapping their labels.

## 1.4.86

- Show browser clock drift and offer manual time sync for individual or paired online Linux hosts. Zone changes are separate.
- Recalculate the local shutdown time after clock corrections.
- Cache only MacPorts distfiles on Intel runners.

## 1.4.85

- Persist a local shutdown time as an alternative to the existing countdown. Resolve the next occurrence on the host at every start.
- Show the selected device's local date, time, zone, UTC offset, next shutdown and remaining time in Remote System. Support clock settings through HTTP, WebSocket and local controls.
- Preserve existing duration settings and confirm changes only after storage succeeds.

## 1.4.84

- Add a read-only ESP-NOW tab to the remote with serial connection status, RX/TX counters, errors and recent events including discovery packets.
- Share mapping undo and redo with the desktop and group remote movement, crop, warp and stream edits by gesture.
- Show media advice under SYSTEM in EDIT and RUN. Flag the tab in red for warnings only.

## 1.4.83

- Add fullscreen for the entire browser remote. Move keyboard shortcuts and media conversion to SYSTEM.
- Select the active conversion profile remotely and confirm signed updates from the paired browser. Check session saving before restart.
- Align remote timeline targets with shared FN70 and global FN0.

## 1.4.82

- Use FN70 across MOPPER devices and reserve FN71 for video ID discovery and assignment. Playback sends no presence reply.
- Remove instance routing from system settings and migrate old directed marker targets to shared MOPPER events.
- Combine Linux and macOS release preparation and add a fallback for the published version lookup.

## 1.4.75 — Linux Universal Beta

- Two timeline range controls: pause after playback (0–120 s) and start delay (0–5 s), in desktop tools and Remote.
- Triggered videos ignore further triggers during the delay, playback and post-playback pause.
- Existing pause settings migrated; manual pause freezes waiting timers.
- See [original notes and test limitations](docs/history/1.4/CHANGES_1.4.75.md).

## Earlier releases

See the original [1.4 release notes](docs/history/1.4/) and [1.3 release notes](docs/history/1.3/). These are preserved without rewriting their historical claims.
