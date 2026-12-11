#!/usr/bin/env python3
"""Local signed Linux beta release preparation. No private key leaves this machine."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import re
import shutil
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
REPO = "RaumZeitPiraten/Mopper-Releases"

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--publish", action="store_true", help="Publish signed beta assets after explicit confirmation")
    args = p.parse_args()
    key, out = args.key.resolve(strict=True), args.output.resolve()
    if key.is_relative_to(ROOT) or out.is_relative_to(ROOT) or key.is_relative_to(out):
        p.error("Key and output must be separate and outside the checkout")
    if out.exists():
        p.error("Output must be a new directory")
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        p.error("Invalid version")
    run("git", "-C", str(ROOT), "diff", "--quiet", "HEAD", "--")
    pub = ROOT / "trusted_pubkey.pem"
    actual = run("openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER", stdout=subprocess.PIPE).stdout
    expected = run("openssl", "pkey", "-pubin", "-in", str(pub), "-outform", "DER", stdout=subprocess.PIPE).stdout
    if actual != expected:
        p.error("Private key does not match installed MOPPER public key")
    notes = (ROOT / "RELEASE_NOTES.txt").read_text().strip()
    if len(notes) > 2000:
        p.error("Release notes too long")
    with tempfile.TemporaryDirectory(prefix="mopper-release-") as tmp:
        stage = Path(tmp)
        archive = stage / f"mapper-{version}-universal-sources.tar.gz"
        run("git", "-C", str(ROOT), "archive", "--format=tar.gz", "--output=" + str(archive), "HEAD")
        data = archive.read_bytes()
        if not 0 < len(data) < 40 * 1024 * 1024:
            p.error("Archive size exceeds updater limit")
        with tarfile.open(archive, "r:gz") as t:
            members = t.getmembers()
            if len(members) > 3000 or any(not (m.isfile() or m.isdir()) or m.size > 20 * 1024 * 1024 for m in members):
                p.error("Archive incompatible with updater")
            for name in ("VERSION", "RELEASE_VARIANT", "trusted_pubkey.pem", "updater.py", "build.sh"):
                if not t.getmember(name).isfile():
                    p.error("Required file missing")
            if t.extractfile("VERSION").read().decode().strip() != version or t.extractfile("RELEASE_VARIANT").read().strip() != b"universal" or t.extractfile("trusted_pubkey.pem").read() != pub.read_bytes():
                p.error("Archive metadata mismatch")
        for arch in ("x86_64", "aarch64"):
            platform = "linux-" + arch
            manifest = stage / (platform + "-universal.json")
            manifest.write_text(json.dumps(dict(version=version, channel="beta", platform=platform, variant="universal", archive=archive.name, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), notes=notes), indent=2) + "\n")
            sig = manifest.with_suffix(".json.sig")
            run("openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(manifest), "-out", str(sig))
            run("openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(pub), "-in", str(manifest), "-sigfile", str(sig))
        shutil.copytree(stage, out / "updates" / "beta")
    assets = sorted((out / "updates" / "beta").iterdir())
    print("Signed migration files:", out / "updates" / "beta")
    if args.publish:
        run("gh", "auth", "status")
        if input(f"Publish public beta {version} to {REPO}? Type {version}: ") != version:
            print("Publication cancelled; signed files retained.")
            return
        publish(assets, version, notes, pub, out)
        print("GitHub beta published and downloaded assets verified.")

def publish(assets, version, notes, pub, out):
    """Update an existing beta without deleting previous versioned archives."""
    info = json.loads(run("gh", "release", "view", "beta", "--repo", REPO,
                          "--json", "assets,isDraft,isPrerelease",
                          stdout=subprocess.PIPE).stdout)
    if info["isDraft"] or not info["isPrerelease"]:
        raise RuntimeError("Expected existing public beta prerelease")
    names = {a["name"] for a in info["assets"]}
    manifests = [p for p in assets if p.name.endswith(".json")]
    signatures = [p.with_suffix(".json.sig") for p in manifests]
    archive, = [p for p in assets if p.name.endswith(".tar.gz")]
    if archive.name in names:
        raise RuntimeError("Versioned archive already exists; do not overwrite a released version")
    backup = out / "previous-beta"
    backup.mkdir()
    for m, sig in zip(manifests, signatures):
        run("gh", "release", "download", "beta", "--repo", REPO,
            "--pattern", m.name, "--pattern", sig.name, "--dir", str(backup))
        run("openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(pub),
            "-in", str(backup / m.name), "-sigfile", str(backup / sig.name))
        old = json.loads((backup / m.name).read_text())
        if old.get("channel") != "beta" or old.get("platform") != m.name.removesuffix("-universal.json") or old.get("variant") != "universal":
            raise RuntimeError("Existing manifest metadata mismatch")
        if tuple(map(int, old["version"].split("."))) >= tuple(map(int, version.split("."))):
            raise RuntimeError("Release version must increase")
        if old["archive"] not in names:
            raise RuntimeError("Previous archive missing")
    run("gh", "release", "upload", "beta", str(archive), "--repo", REPO)
    try:
        # A concurrent reader may briefly see mismatched signatures. It fails closed.
        for m, sig in zip(manifests, signatures):
            run("gh", "release", "upload", "beta", str(sig), str(m), "--clobber", "--repo", REPO)
        with tempfile.TemporaryDirectory(prefix="mopper-verify-") as tmp:
            for p in assets:
                run("gh", "release", "download", "beta", "--repo", REPO,
                    "--pattern", p.name, "--dir", tmp)
                if (Path(tmp) / p.name).read_bytes() != p.read_bytes():
                    raise RuntimeError("Published asset differs: " + p.name)
    except Exception:
        print("Publication interrupted; restoring previous signed manifests.", file=sys.stderr)
        for m, sig in zip(manifests, signatures):
            run("gh", "release", "upload", "beta", str(backup / sig.name),
                str(backup / m.name), "--clobber", "--repo", REPO)
        raise
    run("gh", "release", "edit", "beta", "--repo", REPO,
        "--title", "MOPPER Beta " + version, "--notes", notes)


if __name__ == "__main__":
    main()
