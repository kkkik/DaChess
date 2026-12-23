"""Install a verified official Stockfish 19 binary next to Hisn."""

import hashlib
import os
import platform
import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import tables
from endings import ROOT

RELEASE = "https://github.com/official-stockfish/Stockfish/releases/download/sf_19/"
DIGESTS = {
    "stockfish-linux-arm64-universal.tar.gz": "fe26cfd1d9db4c8af3d21e24d9ff34cacb31c1f940085a7583da11796f2bac01",
    "stockfish-linux-riscv64-universal.tar.gz": "d4b4d118c003bc669a939d9fb208e3ef6b367730fd79a70dbc278b18475df3d1",
    "stockfish-linux-x86-64-universal.tar.gz": "9defc0d4e55d49c65a6d042f3e571a39fcea499ade6dbe741b53b8c65e03611f",
    "stockfish-macos-universal.tar.gz": "a1f0e3bcc5a6927a11fe6fc8e54a779754645f3c2bae2cf13420fd1957adaa77",
    "stockfish-windows-arm64-universal.zip": "8372ad3f0d7276deb2c70f801f541ec7db463219fc6d9c7592864e542aa4f401",
    "stockfish-windows-x86-64-universal.zip": "3c8bf1f9ea66a09350a40df4f632288285ac206d99f33ab5842c408fc30b48a7",
}


def archive_name():
    system = platform.system().lower()
    machine = platform.machine().lower()
    arch = {"amd64": "x86-64", "x86_64": "x86-64", "aarch64": "arm64"}.get(machine, machine)
    if system == "darwin":
        return "stockfish-macos-universal.tar.gz"
    suffix = ".zip" if system == "windows" else ".tar.gz"
    return f"stockfish-{system}-{arch}-universal{suffix}"


def install(name, stream):
    if name not in DIGESTS:
        raise ValueError("Unsupported platform. Set HISN_STOCKFISH to a local executable.")
    folder = ROOT / "bin"
    folder.mkdir(exist_ok=True)
    windows = name.endswith(".zip")
    exe = "stockfish.exe" if windows else "stockfish"
    binary = name.removesuffix(".tar.gz").removesuffix(".zip") + (".exe" if windows else "")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        archive, dest = Path(temp) / name, Path(temp) / exe
        digest = hashlib.sha256()
        with archive.open("wb") as output:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                output.write(chunk)
        if digest.hexdigest() != DIGESTS[name]:
            raise ValueError("Stockfish checksum mismatch. Installation aborted.")
        if windows:
            with zipfile.ZipFile(archive) as package:
                member = next(m for m in package.namelist() if Path(m).name == binary)
                with package.open(member) as src, dest.open("wb") as out:
                    shutil.copyfileobj(src, out)
        else:
            with tarfile.open(archive, "r:gz") as package:
                member = next(m for m in package if m.isfile() and Path(m.name).name == binary)
                with package.extractfile(member) as src, dest.open("wb") as out:
                    shutil.copyfileobj(src, out)
        dest.chmod(0o755)
        os.replace(dest, folder / exe)
    return folder / exe


if __name__ == "__main__":
    name = archive_name()
    if name not in DIGESTS:
        sys.exit("Unsupported platform. Set HISN_STOCKFISH to a local executable.")
    print("Installing Stockfish 19 from", RELEASE + name)
    with urllib.request.urlopen(RELEASE + name, timeout=90) as source:
        print(install(name, source))
    try:
        tables.fetch()
    except (OSError, ValueError, tarfile.TarError) as exc:
        print(
            f"Stockfish installed. Optional tables unavailable ({exc}). Retry with python tables.py."
        )
