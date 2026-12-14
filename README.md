# MOPPER

Projection mapping and interactive media software by RaumZeitPiraten.

[![Published beta](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fapi.github.com%2Frepos%2FRaumZeitPiraten%2FMopper-Releases%2Freleases%2Ftags%2Fbeta&query=%24.name&label=Release&color=16876e)](https://github.com/RaumZeitPiraten/Mopper-Releases/releases/tag/beta)

[Download the current beta](https://github.com/RaumZeitPiraten/Mopper-Releases/releases/tag/beta) · [Source version](VERSION) · [Builds](https://github.com/RaumZeitPiraten/Mopper/actions/workflows/build.yml) · [Changelog](CHANGELOG.md)

The badge tracks the published beta. The source version can be ahead of the downloads.

## Installation and updates

| Platform | Download |
| --- | --- |
| Ubuntu / Debian on Intel or AMD | Linux x86-64 package |
| Raspberry Pi with a 64-bit OS | Linux ARM64 package |
| Mac with Apple Silicon | `macos-arm64.dmg` |
| Mac with Intel processor | `macos-intel.dmg` |

Choose the files matching the version in the release title. Older archives may remain available. On macOS, copy MOPPER.app from the disk image to a writable Applications folder. Keep a backup of your current app. Older Mac builds without an update channel require this manual step once.

Use **SYSTEM → UPDATE** to check for signed beta updates. The Mac updater requires Python 3 and OpenSSL 3. **SYSTEM → ZURÜCK** restores a previous installation when a backup exists.

## Features

- Multi-projector mapping, warping, soft edges and media layers.
- Video, images, cameras and shader sources; timeline, fades and effects.
- SIMPLE and ADVANCED pizza menus; EDIT and RUN modes.
- Local browser remote with WebSocket control, live output previews and multi-instance hub.
- Audio and ESP-NOW triggers, timeline markers, start delays and loop pauses.
- Media proxy conversion for lower-powered systems.
- Extensible plugin interface; optional plugins are distributed separately.

## ESP-NOW

All MOPPER devices share FN70. FN71 reports an assigned video ID on syncALL, a matching individual query or a new ID assignment. Playback does not send FN71. Keep older devices that interpret FN71 as a trigger off the mesh until updated.

## Remote control

Open REMOTE and scan the QR code on a device on the same trusted network. Use the IP address if local hostnames do not resolve. Pair each instance separately.

## Development

The [build workflow](.github/workflows/build.yml) compiles the shared source for all four targets. Feature branches run builds without publishing. A successful build on `integration/cross-platform` can queue a newer beta for the protected release job. Check the [release page](https://github.com/RaumZeitPiraten/Mopper-Releases/releases/tag/beta) for publication.

For local Linux builds with the dependencies installed, run `bash build.sh --universal`. See [build instructions](docs/BUILD.md) and [contributor notes](AGENTS.md). Test on real projectors and audio hardware before a show.

Private plugins, sessions, credentials and signing keys must stay out of public packages. Third-party licenses apply to their respective components.
