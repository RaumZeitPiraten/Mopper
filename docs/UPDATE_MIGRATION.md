# Signed GitHub updates — migration plan

Status: development only. No public release or production switch is authorized by this commit.

## Distribution contract

Public repository: RaumZeitPiraten/Mopper-Releases. Channel tags: beta and stable.
Each channel contains linux-x86_64-universal.json, linux-aarch64-universal.json,
their detached .sig files and the versioned mapper-VERSION-universal-sources.tar.gz
named in the signed manifests. These use the existing Ed25519 public key and archive
SHA-256 contract. No GitHub token is required on a client.

The existing archive format exposes source code; publishing it requires explicit
approval of its contents and distribution rights. Do not publish the private
development repository or optional private plugins. A binary-only update format
would require a separate implementation and validation.

## Linux migration

Existing installations first need a signed legacy-server update containing the
new updater. Default remains legacy. On a test machine only, set the persistent
file `~/.local/share/mapper/update_source` (or the corresponding XDG data path)
to the single line `github` after the signed GitHub channel is published.
The environment variable MOPPER_UPDATE_SOURCE overrides this setting.
Set the file back to `legacy` to restore the previous source; no silent
fallback on signature or download failure. Validate both architectures,
tampered packages, rollback and running-session preservation before enabling
GitHub by default in a migration release.

## macOS

The existing Linux updater uses a versioned source tree and local compilation,
not app bundles. A macOS updater must verify signed architecture-specific assets,
validate the app and OS compatibility, preserve sessions and replace the app
safely with rollback. It is not enabled yet. Developer ID signing/notarization
and redistribution of bundled dependencies must be decided separately.

## Release credentials

Keep the existing Ed25519 private key on the owner's trusted signing machine.
Never add it to Git or send it through chat. The GitHub publisher needs its own
limited release-writing credential, separate from the signing key. Until a
public distribution repository and an approved payload exist, only private
CI artifacts should be produced.
