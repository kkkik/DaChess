"""Optional verified, resumable five-piece Syzygy installation."""

import argparse
import hashlib
import json
import os
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess.syzygy

import tables

BASE = "https://tablebase.lichess.ovh/tables/standard/3-4-5-"
MANIFEST = Path(__file__).with_name("syzygy5.json")


def manifest():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    names = set(chess.syzygy.tablenames(piece_count=5)) - set(
        chess.syzygy.tablenames(piece_count=4)
    )
    expected = {n + ext for n in names for ext in (".rtbw", ".rtbz")}
    if set(data) != expected:
        raise ValueError("Incomplete or unexpected Syzygy manifest")
    return data


def copy_verified(stream, target, checksum):
    digest = hashlib.sha256()
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        temp_path = Path(temp) / target.name
        with temp_path.open("wb") as f:
            while chunk := stream.read(1 << 20):
                digest.update(chunk)
                f.write(chunk)
        if digest.hexdigest() != checksum:
            raise ValueError("Table checksum mismatch for " + target.name)
        os.replace(temp_path, target)


def fetch(item):
    name, digest = item
    target = tables.DIRECTORY / name
    if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
        return True
    url = BASE + ("wdl/" if name.endswith(".rtbw") else "dtz/") + name
    for delay in (0, 1, 4):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(url, timeout=90) as stream:
                copy_verified(stream, target, digest)
            return True
        except (OSError, ValueError) as e:
            print(name, e, flush=True)
    return False


def install(workers=4):
    if not tables.available():
        tables.fetch()
    data = manifest()
    with ThreadPoolExecutor(workers) as pool:
        count = 0
        for i, ok in enumerate(pool.map(fetch, data.items()), 1):
            count += int(ok)
            if i % 10 == 0:
                print(f"{count}/{len(data)} five-piece files verified", flush=True)
    if count != len(data):
        raise SystemExit("Incomplete installation. Run five.py again to resume.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    install(parser.parse_args().workers)
