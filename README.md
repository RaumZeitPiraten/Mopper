# MOPPER

Projection mapping and interactive media software by RaumZeitPiraten.

**Development status:** Linux Universal Beta 1.4.75. The cross-platform integration branch combines the Linux baseline with macOS support from the separate 1.4.27 port; native build validation is pending. A unified 1.5.0 release has not yet been built or validated.

## Features

- Multi-projector mapping, warping, soft edges and media layers.
- Video, images, cameras and shader sources; timeline, fades and effects.
- SIMPLE and ADVANCED pizza menus; EDIT and RUN modes.
- Local browser remote with WebSocket control, live output previews and multi-instance hub.
- Audio and ESP-NOW triggers, timeline markers, start delays and loop pauses.
- Media proxy conversion for lower-powered systems.
- Extensible plugin interface; optional plugins are distributed separately.

## Platform status

| Platform | Status |
| --- | --- |
| Linux x86-64 | Current development baseline |
| Raspberry Pi ARM64 | Current development baseline |
| macOS Intel | Port exists on `port/macos`; integration in progress |
| macOS Apple Silicon | Port exists on `port/macos`; integration in progress |
| Windows | Future work |

Native builds and hardware tests are required before declaring the unified release stable.

## Linux installation

On supported Ubuntu/Debian-based systems, from a clean release archive:

```bash
bash install.sh
```

The installer checks dependencies and compiles locally. For development builds:

```bash
bash build.sh --universal
```

The current build script uses C++17, SDL2, SDL2_image, GStreamer, OpenGL and GLib/GIO. See the script for dependency details. The existing installation uses the internal `mapper` data paths for compatibility. Linux updates remain signed and available through SYSTEM → UPDATE.

## macOS (integration preview)

See [build instructions](docs/BUILD.md) and [integration status](docs/INTEGRATION.md). The CI workflow builds four native architectures, but its binaries are not standalone distribution packages.

## Remote control

Enable REMOTE, open the QR code and connect a browser on the same local network. The hub discovers other instances; pair each separately. Use the IP address if local hostname resolution fails. Remote access is intended for trusted local networks.

## Development

- `main`: Linux baseline.
- `archive/linux-1.4.27`: original shared baseline.
- `port/macos`: macOS port.
- `integration/cross-platform`: integration work.

Read [AGENTS.md](AGENTS.md) before changing code. Use feature branches and review changes across platforms. Tests are in `tests/`; full native builds and real GPU/projector tests are still necessary.

## Documentation

- [Changelog](CHANGELOG.md)
- [Historical release notes](docs/history/README.md)
- [Mesh protocol draft](ParaSights_meshMOPPER_Protokollentwurf_v0.1.md)
- [Plugin controls](PLUGIN_CONTROLS.md)

Private plugins, sessions, credentials and private signing keys must not be committed or included in public releases. The bundled public verification key is not secret. The main application's distribution license still needs to be agreed before public release; third-party license files remain applicable.
