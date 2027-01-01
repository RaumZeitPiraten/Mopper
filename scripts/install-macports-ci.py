#!/usr/bin/env python3
"""Install the official MacPorts package for the Intel CI runner."""
import json
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

def main():
    if subprocess.check_output(["uname", "-m"], text=True).strip() != "x86_64":
        raise RuntimeError("Intel runner required")
    major = subprocess.check_output(["sw_vers", "-productVersion"], text=True).split(".")[0]
    names = {"15": "Sequoia", "14": "Sonoma"}
    name = names[major]
    url = "https://api.github.com/repos/macports/macports-base/releases/latest"
    request = urllib.request.Request(url)
    token = os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(request, timeout=30) as f:
        release = json.load(f)
    pattern = re.compile(r"MacPorts-[0-9.]+-" + major + r"-" + name + r"\.pkg$")
    matches = [a for a in release["assets"] if pattern.fullmatch(a["name"])]
    if len(matches) != 1:
        raise RuntimeError("No unique official MacPorts installer for " + name)
    asset = matches[0]
    with tempfile.TemporaryDirectory() as tmp:
        package = Path(tmp)/asset["name"]
        subprocess.run(["curl", "--fail", "--location", "--proto", "=https", "--output", str(package), asset["browser_download_url"]], check=True)
        subprocess.run(["pkgutil", "--check-signature", str(package)], check=True)
        subprocess.run(["sudo", "installer", "-pkg", str(package), "-target", "/"], check=True)

if __name__ == "__main__":
    main()
