# Local beta release tool

The first migration uses a source archive, because existing Linux updaters cannot install the new binary format. It creates the exact same signed assets for GitHub and the existing web server. The private key never leaves the signing computer.

From a trusted checkout of integration/cross-platform, with Python 3, Git, OpenSSL and authenticated GitHub CLI:

    python3 tools/release_beta.py --key /absolute/path/to/private.pem --output ~/mopper-release-1.4.76 --publish

Use a fresh output directory. Omit --publish to prepare offline only. Publication requires typing the version. The tool creates the first beta release, not an overwrite of an existing release. Review source distribution rights and the secret scan before signing. Test the GitHub assets before copying the generated updates/beta folder to the existing One.com update directory; do not overwrite stable or full/lite manifests. This migration supports universal Linux installations only. macOS automatic updating is not enabled. Later releases can use the native CI binary artifacts after compatibility testing; channel replacement needs a separate safe publishing workflow.
