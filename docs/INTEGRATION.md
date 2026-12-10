# Cross-platform integration (pre-alpha)

Linux 1.4.75 and the macOS port based on 1.4.27 are merged at source level. VERSION stays 1.4.75 until a validated release is created. The old port documentation describes historical tests, not validation of this merged version.

- Preserve the latest Linux media optimizer arguments and hidden-output creation while incorporating macOS executable paths, native capture/dialogs and legacy OpenGL setup.
- The new remote power commands use System Events on macOS, subject to OS permission. Linux continues to use systemctl. macOS autostart is managed through Login Items; no Linux desktop-file installation on macOS.
- macOS uses UDP discovery for now; Bonjour DNS-SD integration, plugin compatibility, remote preview and session restart require further work/testing. The signed Linux update channel must not be used for macOS.
- CI uses native Linux x86-64/ARM64 and macOS Intel/ARM64 runners. Homebrew is used on both CI Mac architectures; the original MacPorts Intel local installer is preserved. CI artifacts are development binaries, not portable installers, and may require the same dependencies as the runner. Sonoma compatibility needs testing with actual libraries on Sonoma.
- No signing secrets are needed for CI. Do not publish these artifacts as stable or overwrite the Linux update channel. Windows, standalone macOS packaging, eGPU tests, and platform-specific plugins remain pending.
