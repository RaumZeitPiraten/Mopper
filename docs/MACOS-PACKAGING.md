# macOS development packages

The CI pipeline builds a native MOPPER.app for Intel and Apple Silicon and archives it with ditto.
The archives are private CI artifacts, not released updates. They are ad-hoc signed, not notarized.
They still link against Homebrew libraries installed on the corresponding build runner; see
macos-runtime-dependencies.txt for direct dependencies. They are NOT standalone apps.
Intel CI uses Homebrew in /usr/local, while the existing local Intel source installer uses
MacPorts in /opt/local. Do not mix those dependency sets. The local installer remains available.

Before distributing standalone packages, bundle the full dependency closure (including GStreamer
plugins and scanner, Python and FFmpeg where needed), fix Mach-O load paths, include redistribution
notices, test media and remote functionality, verify minimum OS versions of every dependency,
and decide on Developer ID signing/notarization. Test on Sonoma Intel and Apple Silicon hardware.
SYSTEM > UPDATE remains explicitly disabled on macOS until signed app replacement with rollback
has been implemented and tested. No Linux update package may be applied to a Mac.
