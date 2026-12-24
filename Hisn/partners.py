"""Fetch verified optional UCI engines into bin/. No third-party executables in Git."""

import argparse
import hashlib
import json
import os
import platform
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = json.loads((ROOT / "engines.json").read_text(encoding="utf-8"))


def executable(name):
    override = os.getenv("HISN_" + name.upper())
    if override:
        return Path(override)
    return ROOT / "bin" / (name + (".exe" if os.name == "nt" else ""))


def variant(name, arch):
    system = platform.system().lower()
    cpu = platform.machine().lower()
    if cpu in ("arm64", "aarch64"):
        if system == "darwin":
            return "macos-neon" if name == "plentychess" else "macos"
        return system + "-neon"
    if cpu not in ("x86_64", "amd64") or system not in ("windows", "linux"):
        return None
    if arch == "auto":
        flags = Path("/proc/cpuinfo")
        avx = flags.exists() and " avx2 " in flags.read_text()
        if avx and name in ("stormphrax", "viridithas"):
            required = (
                {"bmi2"}
                if name == "stormphrax"
                else {"bmi1", "bmi2", "fma", "f16c", "movbe", "abm"}
            )
            avx = required.issubset(flags.read_text().split())
        arch = "avx2" if avx else "generic"
    return system + "-" + arch


def install(name, arch="auto"):
    key = variant(name, arch)
    if key not in ASSETS[name]:
        print(f"{name} not packaged for this device. Set HISN_{name.upper()} to a UCI executable.")
        return
    item = ASSETS[name][key]
    folder = ROOT / "bin"
    folder.mkdir(exist_ok=True)
    target = folder / (name + (".exe" if os.name == "nt" else ""))
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == item["sha256"]:
        print(name, "already verified")
        return
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        out = Path(tmp) / name
        print("Downloading", item["url"], flush=True)
        digest = hashlib.sha256()
        with urllib.request.urlopen(item["url"], timeout=90) as source, out.open("wb") as dest:
            while block := source.read(1024 * 1024):
                dest.write(block)
                digest.update(block)
                if dest.tell() > item["size"]:
                    raise ValueError("Unexpected file size")
        if out.stat().st_size != item["size"] or digest.hexdigest() != item["sha256"]:
            raise ValueError(f"Failed verification for {name}")
        out.chmod(0o755)
        os.replace(out, target)
    print("Verified", name, key)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--arch", choices=["auto", "generic", "avx2", "avx512"], default="auto")
    args = p.parse_args()
    for label in ASSETS:
        try:
            install(label, args.arch)
        except (OSError, ValueError) as exc:
            print(f"Could not install {label}: {exc}")
