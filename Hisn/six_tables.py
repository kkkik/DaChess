"""Small optional set of six-piece tables with complete five-piece dependencies."""

import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess.syzygy

import five
import tables

CLASSES = (
    "KBBvKBB",
    "KBBvKBN",
    "KBBvKNN",
    "KBNvKBN",
    "KBNvKNN",
    "KNNvKNN",
    "KRRvKRR",
    "KRBvKRB",
    "KRBvKRN",
    "KRNvKRN",
)
BASE = "https://tablebase.lichess.ovh/tables/standard/6-"
FOLDER = tables.DIRECTORY.parent / "syzygy6"


def manifest():
    digests = json.loads(Path(__file__).with_name("syzygy6.json").read_text(encoding="utf-8"))
    if set(digests) != {name + ext for name in CLASSES for ext in (".rtbw", ".rtbz")}:
        raise ValueError("Unexpected six-piece file list")
    return digests


def fetch(item):
    name, digest = item
    path = FOLDER / name
    if path.is_file():
        state = hashlib.sha256()
        with path.open("rb") as f:
            while data := f.read(1 << 20):
                state.update(data)
        if state.hexdigest() == digest:
            return name
    for delay in (0, 1, 4):
        time.sleep(delay)
        try:
            with urllib.request.urlopen(
                BASE + ("wdl/" if name.endswith(".rtbw") else "dtz/") + name, timeout=120
            ) as stream:
                five.copy_verified(stream, path, digest)
            return name
        except (OSError, ValueError) as exc:
            print(name, exc, flush=True)
    raise RuntimeError(f"Retry six_tables.py to finish {name}")


def attach(tb):
    if tables.coverage(tb) < 5 or not FOLDER.is_dir():
        return 0
    count = 0
    for name in CLASSES:
        paths = [FOLDER / (name + ext) for ext in (".rtbw", ".rtbz")]
        if all(path.is_file() for path in paths):
            for path in paths:
                tb.add_file(str(path))
            count += 1
    return count


if __name__ == "__main__":
    five.install()
    FOLDER.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for file in pool.map(fetch, manifest().items()):
            print(file, "verified", flush=True)
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
        if attach(tb) != len(CLASSES):
            raise SystemExit("Incomplete table installation")
