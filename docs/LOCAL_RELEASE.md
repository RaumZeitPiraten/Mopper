# Local beta release tool

The beta publisher signs a source archive using the existing offline key. On the trusted signing machine, run:

    python3 tools/release_beta.py --key /absolute/path/to/private.pem --output ~/mopper-release-1.4.77 --publish

Use a fresh output directory. Omit --publish for offline preparation. The existing public beta release must exist. Publication requires typing the version. The tool verifies previous signed manifests, requires an increasing version, retains previous archives, uploads the new archive first, replaces signed manifests, then downloads and compares all new assets. On a replacement error it attempts restoration from the local previous-beta backup. Do not run multiple publishers concurrently. Clients checking during manifest replacement can briefly see a signature mismatch and must retry; no unsigned update can be installed. If restoration fails, restore the backed-up manifests and signatures manually. Stable and full/lite channels are untouched. No One.com upload is needed for installations already migrated to GitHub. macOS automatic updating is not enabled. The source format remains intentional for this first follow-up test.
