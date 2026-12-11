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
import zipfile
import plistlib

ROOT = Path(__file__).resolve().parents[1]
REPO = "RaumZeitPiraten/Mopper-Releases"

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--key", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--publish", action="store_true", help="Publish signed beta assets after explicit confirmation")
    p.add_argument("--mac-ci-run", type=int, help="Download both macOS app ZIPs from a successful CI run for this exact commit")
    p.add_argument("--mac-arch", choices=("intel", "arm64"), action="append", help="Select successful Mac jobs individually (default: both)")
    p.add_argument("--linux-binaries", action="store_true", help="Also publish signed architecture-specific Linux runtime packages; source manifests remain the default")
    args = p.parse_args()
    if args.linux_binaries and not args.mac_ci_run:
        p.error("--linux-binaries requires --mac-ci-run")
    if args.mac_arch and not args.mac_ci_run:
        p.error("--mac-arch requires --mac-ci-run")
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
        if args.mac_ci_run:
            prepare_mac(stage, args.mac_ci_run, version, notes, key, pub, args.mac_arch or ("intel", "arm64"))
        if args.linux_binaries:
            prepare_linux(stage, args.mac_ci_run, version, notes, key, pub)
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

def prepare_mac(stage, run_id, version, notes, key, pub, arches):
    source = "RaumZeitPiraten/Mopper"
    info = json.loads(run("gh", "run", "view", str(run_id), "--repo", source,
                          "--json", "headSha,conclusion,status,jobs", stdout=subprocess.PIPE).stdout)
    head = run("git", "-C", str(ROOT), "rev-parse", "HEAD", stdout=subprocess.PIPE).stdout.decode().strip()
    if info["headSha"] != head or info["status"] != "completed":
        raise RuntimeError("CI run must be completed for the exact checked-out commit")
    for arch in dict.fromkeys(arches):
        platform = "macos-" + arch
        if not any(j["conclusion"] == "success" and (", " + platform + ",") in j["name"] for j in info["jobs"]):
            raise RuntimeError("Selected macOS job did not succeed: " + platform)
        filename = f"MOPPER-{version}-{platform}-media-experimental.zip"
        with tempfile.TemporaryDirectory(prefix="mopper-mac-ci-") as tmp:
            run("gh", "run", "download", str(run_id), "--repo", source,
                "--name", "mopper-" + platform + "-media-experimental", "--dir", tmp)
            artifact = Path(tmp) / filename
            if not artifact.is_file() or not 0 < artifact.stat().st_size <= 512 * 1024 * 1024:
                raise RuntimeError("Missing or oversized macOS artifact")
            with zipfile.ZipFile(artifact) as z:
                prefix = "MOPPER.app/Contents/"
                resources = prefix + "Resources/"
                meta = plistlib.loads(z.read(prefix + "Info.plist"))
                if meta["CFBundleIdentifier"] != "eu.ellerich.mopper" or meta["CFBundleShortVersionString"] != version:
                    raise RuntimeError("macOS app metadata mismatch")
                if z.read(resources+"trusted_pubkey.pem") != pub.read_bytes() or z.read(resources+"VERSION").decode().strip() != version:
                    raise RuntimeError("macOS app verification key or version mismatch")
                for path in (resources+"mac_update.py", resources+"update-ui.sh", prefix+"MacOS/MOPPER", resources+"pimapper-modular"):
                    z.getinfo(path)
            shutil.copyfile(artifact, stage / filename)
            dmg = Path(tmp) / f"MOPPER-{version}-{platform}.dmg"
            if not dmg.is_file() or not 0 < dmg.stat().st_size <= 512*1024*1024:
                raise RuntimeError("Missing or oversized macOS DMG")
            shutil.copyfile(dmg, stage / dmg.name)
        payload = stage / filename
        with payload.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        manifest = stage / (platform + ".json")
        manifest.write_text(json.dumps(dict(version=version, channel="beta", platform=platform, archive=filename, sha256=digest, bytes=payload.stat().st_size, notes=notes), indent=2) + "\n")
        sig = manifest.with_suffix(".json.sig")
        run("openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(manifest), "-out", str(sig))
        run("openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(pub), "-in", str(manifest), "-sigfile", str(sig))

def validate_elf_header(header, machine):
    if len(header) != 64 or header[:6] != b"\x7fELF\x02\x01" or int.from_bytes(header[18:20], "little") != machine:
        raise RuntimeError("Linux architecture mismatch: expected ELF64 little-endian machine " + str(machine) + ", got " + header[:6].hex() + "/" + str(int.from_bytes(header[18:20], "little")))

def prepare_linux(stage, run_id, version, notes, key, pub):
    source = "RaumZeitPiraten/Mopper"
    info = json.loads(run("gh", "run", "view", str(run_id), "--repo", source,
                          "--json", "headSha,status,jobs", stdout=subprocess.PIPE).stdout)
    head = run("git", "-C", str(ROOT), "rev-parse", "HEAD", stdout=subprocess.PIPE).stdout.decode().strip()
    if info["headSha"] != head or info["status"] != "completed":
        raise RuntimeError("Linux artifacts must match the exact completed build")
    for arch, target, machine in (("x86_64", "linux-x86_64", 62), ("aarch64", "linux-arm64", 183)):
        if not any(j["conclusion"] == "success" and (", " + target + ",") in j["name"] for j in info["jobs"]):
            raise RuntimeError("Linux build did not succeed: " + target)
        platform = "linux-" + arch
        filename = f"mapper-{version}-universal-{platform}-binary.tar.gz"
        with tempfile.TemporaryDirectory(prefix="mopper-linux-ci-") as tmp:
            run("gh", "run", "download", str(run_id), "--repo", source,
                "--name", "mopper-" + target + "-runtime", "--dir", tmp)
            artifact = Path(tmp) / filename
            data = artifact.read_bytes()
            if not 0 < len(data) < 40 * 1024 * 1024:
                raise RuntimeError("Linux archive too large")
            with tarfile.open(artifact, "r:gz") as t:
                members = t.getmembers()
                if len(members) > 3000 or any(not (m.isfile() or m.isdir()) or m.size > 20*1024*1024 or Path(m.name).is_absolute() or ".." in Path(m.name).parts for m in members):
                    raise RuntimeError("Invalid Linux archive")
                for name in ("VERSION", "RELEASE_VARIANT", "trusted_pubkey.pem", "updater.py", "pimapper-modular", "launcher.sh", "update-ui.sh"):
                    if not t.getmember(name).isfile():
                        raise RuntimeError("Missing runtime file")
                if t.extractfile("VERSION").read().decode().strip() != version or t.extractfile("RELEASE_VARIANT").read().strip() != b"universal" or t.extractfile("trusted_pubkey.pem").read() != pub.read_bytes():
                    raise RuntimeError("Linux archive metadata mismatch")
                header = t.extractfile("pimapper-modular").read(64)
                validate_elf_header(header, machine)
            shutil.copyfile(artifact, stage / filename)
            deb = Path(tmp) / f"MOPPER-{version}-Linux-{'amd64' if arch == 'x86_64' else 'arm64'}.deb"
            if not deb.is_file() or not 0 < deb.stat().st_size <= 40*1024*1024:
                raise RuntimeError("Missing or oversized DEB")
            shutil.copyfile(deb, stage / deb.name)
        manifest = stage / (platform + "-universal-binary.json")
        manifest.write_text(json.dumps(dict(version=version, channel="beta", platform=platform, variant="universal", format="binary", archive=filename, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), notes=notes), indent=2) + "\n")
        sig = manifest.with_suffix(".json.sig")
        run("openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(manifest), "-out", str(sig))
        run("openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(pub), "-in", str(manifest), "-sigfile", str(sig))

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
    archives = [p for p in assets if p.name.endswith((".tar.gz", ".zip", ".dmg", ".deb"))]
    if any(p.name in names for p in archives):
        raise RuntimeError("Versioned archive already exists; do not overwrite a released version")
    backup = out / "previous-beta"
    backup.mkdir()
    backed_up = []
    for m, sig in zip(manifests, signatures):
        if m.name not in names and sig.name not in names and (m.name.startswith("macos-") or m.name.endswith("-binary.json")):
            continue
        if m.name not in names or sig.name not in names:
            raise RuntimeError("Incomplete existing manifest pair")
        run("gh", "release", "download", "beta", "--repo", REPO,
            "--pattern", m.name, "--pattern", sig.name, "--dir", str(backup))
        run("openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", str(pub),
            "-in", str(backup / m.name), "-sigfile", str(backup / sig.name))
        old = json.loads((backup / m.name).read_text())
        if old.get("channel") != "beta" or old.get("platform") != m.stem.removesuffix("-binary").removesuffix("-universal") or (m.name.startswith("linux-") and old.get("variant") != "universal"):
            raise RuntimeError("Existing manifest metadata mismatch")
        if tuple(map(int, old["version"].split("."))) >= tuple(map(int, version.split("."))):
            raise RuntimeError("Release version must increase")
        if old["archive"] not in names:
            raise RuntimeError("Previous archive missing")
        backed_up.append((m, sig))
    for archive in archives:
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
        for m, sig in backed_up:
            run("gh", "release", "upload", "beta", str(backup / sig.name),
                str(backup / m.name), "--clobber", "--repo", REPO)
        for m, sig in zip(manifests, signatures):
            if (m, sig) not in backed_up:
                for p in (m, sig):
                    subprocess.run(["gh", "release", "delete-asset", "beta", p.name, "--repo", REPO, "--yes"], check=False)
        raise
    run("gh", "release", "edit", "beta", "--repo", REPO,
        "--title", "MOPPER Beta " + version, "--notes", notes)


if __name__ == "__main__":
    main()
