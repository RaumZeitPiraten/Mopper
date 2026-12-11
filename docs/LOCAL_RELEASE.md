# Local beta release tool

The beta publisher signs a source archive using the existing offline key. On the trusted signing machine, run:

    python3 tools/release_beta.py --key /absolute/path/to/private.pem --output ~/mopper-release-1.4.77 --publish

Use a fresh output directory. Omit --publish for offline preparation. The existing public beta release must exist. Publication requires typing the version. The tool verifies previous signed manifests, requires an increasing version, retains previous archives, uploads the new archive first, replaces signed manifests, then downloads and compares all new assets. On a replacement error it attempts restoration from the local previous-beta backup. Do not run multiple publishers concurrently. Clients checking during manifest replacement can briefly see a signature mismatch and must retry; no unsigned update can be installed. If restoration fails, restore the backed-up manifests and signatures manually. Stable and full/lite channels are untouched. No One.com upload is needed for installations already migrated to GitHub. macOS automatic updating is not enabled. The source format remains intentional for this first follow-up test.

## macOS preview assets

Add `--mac-ci-run RUN_ID` to download both bundled macOS ZIP artifacts from a successful build of the exact checked-out commit, verify bundle metadata and pinned key, and sign their manifests locally. The first publication adds macOS manifest pairs to the existing beta. These ZIPs are ad-hoc signed experimental app bundles, not notarized DMGs; real Mac testing is required. The in-app updater downloads a verified ZIP; manual replacement is still required. Python 3.11+ is needed for the publisher. Linux updates remain source-based.

For a completed CI run with one failed Mac job, select an individually successful Mac with `--mac-ci-run RUN_ID --mac-arch arm64` (or `intel`). The exact checkout and selected job success are still mandatory. Linux source release is included as before; an omitted Mac channel is left unchanged. Intel CI now experiments with MacPorts; bundled runtime and license redistribution still require review.

## Protected GitHub publishing

The Publish signed beta workflow is manually dispatched on integration/cross-platform with the successful build run ID and exact VERSION. Configure the release environment with required reviewers and restrict deployment branches to integration/cross-platform before adding secrets. MOPPER_SIGNING_KEY is the existing PEM; MOPPER_RELEASE_TOKEN is a fine-grained token scoped to Mopper-Releases (Contents read/write). Public source artifact reads must be accessible to that token; if not, use a separate read token for source CI. The workflow verifies the exact commit before requesting approval. Do not approve unreviewed changes to release scripts/workflows. The original offline key is no longer offline once uploaded. Keep an offline backup. No secrets are used in ordinary builds. Manual publishing remains available.

1.4.79: protected release additionally publishes signed Linux binary manifests and runtime archives. The fixed source manifests remain compatible with older clients. Clients running 1.4.79 prefer a separately signed same-version binary and fall back to the signed source on dynamic-library incompatibility. First upgrade to 1.4.79 still compiles on older clients; the next upgrade exercises binary installation. No DEB packaging yet.

1.4.80: macOS DMG installation images are published alongside signed ZIP update bundles. New macOS updater can replace a writable MOPPER.app after the user saves projects and quits normally, retaining the old app next to it. Manual rollback remains available via Finder. No Apple notarization yet. Test on a real Mac before relying on this path.

Linux DEBs seed the per-user updater-compatible runtime on first launch without overwriting existing installations. Subsequent in-app updates do not alter dpkg-managed files. The DEB is a bootstrap package; removing it does not delete user data or per-user releases. Built on Ubuntu 24.04; Raspberry Pi OS compatibility must be tested separately.

## 1.4.81 acceptance release

Linux: lock concurrent install/rollback; allow a fresh verified install after rollback without overwriting old release directories; record binary success in update.log. macOS: explicit menu rollback, restore old app if open fails, clearer OpenSSL 3 prerequisite. The macOS runtime still needs compatible Python and OpenSSL 3 for updating; bundled media alone does not guarantee these are installed. Real device acceptance remains mandatory. Apple notarization and redistribution review remain open.
