"""Optional source build of the pinned Stockfish backend on Linux."""

import argparse
import hashlib
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMMIT = "2f24354ca86b97ebfad8914584080d611c80e1c5"
SOURCE = "https://codeload.github.com/official-stockfish/Stockfish/tar.gz/" + COMMIT
SOURCE_SHA = "53cc85eb463f98abebd017e1444612d9c333a583ab581064448c120bf8f2ec8b"
NET = "nn-c4ea7c94357a.nnue"
NET_SHA = "c4ea7c94357a467cbdf5b658634a7318b37dff6ff58c6cc2185e7e21199fb96f"
NET_URLS = [
    "https://tests.stockfishchess.org/api/nn/" + NET,
    "https://raw.githubusercontent.com/official-stockfish/networks/master/" + NET,
]


def verified_copy(source, dest, expected):
    digest = hashlib.sha256()
    with dest.open("wb") as f:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
            f.write(chunk)
    if digest.hexdigest() != expected:
        dest.unlink()
        raise ValueError(f"Invalid digest for {dest.name}")


def obtain(local, urls, dest, expected):
    if local:
        with local.open("rb") as stream:
            verified_copy(stream, dest, expected)
        return
    for url in urls:
        try:
            with urllib.request.urlopen(url, timeout=120) as stream:
                verified_copy(stream, dest, expected)
            return
        except (OSError, ValueError) as exc:
            print(exc)
    raise RuntimeError(f"Could not fetch a verified {dest.name}")


def build(output, jobs, archive=None, network=None):
    if output.exists():
        raise FileExistsError(f"Choose a new --out path. Already installed at {output}")
    output.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        root = Path(tmp).resolve()
        tarball = root / "source.tar.gz"
        obtain(archive, [SOURCE], tarball, SOURCE_SHA)
        with tarfile.open(tarball, "r:gz") as tar:
            for member in tar:
                if not member.isfile():
                    continue
                target = (root / member.name).resolve()
                if not target.is_relative_to(root):
                    raise ValueError("Invalid archive entry")
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, target.open("wb") as dest:
                    shutil.copyfileobj(src, dest)
                if member.mode & 0o111:
                    target.chmod(0o755)
        src = root / ("Stockfish-" + COMMIT) / "src"
        obtain(network, NET_URLS, src / NET, NET_SHA)
        subprocess.run(
            [
                "make",
                f"-j{jobs}",
                "build",
                "ARCH=native",
                "GIT_DATE=20261223",
                "GIT_SHA=" + COMMIT[:8],
                "GIT_DIFFINDEX=",
            ],
            cwd=src,
            check=True,
        )
        binary = src / "stockfish"
        result = subprocess.run(
            [str(binary)],
            cwd=root,
            input="uci\nisready\nquit\n",
            text=True,
            capture_output=True,
            timeout=45,
            check=True,
        )
        if "readyok" not in result.stdout or "uciok" not in result.stdout:
            raise RuntimeError("UCI handshake failed")
        os.replace(binary, output)
        print("Installed", output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, choices=range(1, 33), default=2)
    p.add_argument("--archive", type=Path)
    p.add_argument("--network", type=Path)
    p.add_argument("--out", type=Path, default=ROOT / "bin" / "stockfish-dev")
    args = p.parse_args()
    build(args.out.resolve(), args.jobs, args.archive, args.network)
