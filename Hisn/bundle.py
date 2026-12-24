"""Build a single local, offline Python application for this OS and CPU."""

import argparse
import os
from pathlib import Path
from zipfile import ZipFile

import chess

import partners
import tables
from hisn import ROOT, search_executable

MAIN = """import os, runpy, sys, tempfile, zipfile
from pathlib import Path
with tempfile.TemporaryDirectory(prefix="beatrice-") as folder:
    with zipfile.ZipFile(sys.argv[0]) as package:
        package.extractall(folder)
    root=Path(folder)
    for engine in (root/'bin').iterdir():
        if engine.is_file():
            engine.chmod(0o700)
    for name in ('STOCKFISH','VIRIDITHAS','STORMPHRAX','PLENTYCHESS','RECKLESS'):
        os.environ.pop('HISN_'+name,None)
    sys.path.insert(0,folder)
    ui='--board' in sys.argv
    runpy.run_path(str(root/('board.py' if ui else 'hisn.py')),run_name='__main__')
"""


def build(out):
    suffix = ".exe" if os.name == "nt" else ""
    sources = {p.name: p for p in ROOT.glob("*.py") if p.name != "bundle.py"}
    for name in (
        "board.html",
        "pieces.svg",
        "LICENSE",
        "kqk.dtm",
        "krk.dtm",
        "highlights/Beatrice-7.1.pgn",
        "highlights/Beatrice-8.1.pgn",
        "highlights/Beatrice-8.2.pgn",
        "engines.json",
        "syzygy5.json",
        "syzygy6.json",
        "repertoire.json",
        "trio.json",
        "defense.json",
        "continuations.json",
        "lessons.json",
        "lineage.json",
        "consensus.json",
        "branches.json",
    ):
        sources[name] = ROOT / name
    for name in tables.FILES:
        sources["bin/syzygy4/" + name] = tables.DIRECTORY / name
    for path in Path(chess.__file__).parent.glob("*.py"):
        sources["chess/" + path.name] = path
    for name in ("plentychess", "reckless", "viridithas", "stormphrax"):
        sources["bin/" + name + suffix] = partners.executable(name)
    sources["bin/stockfish" + suffix] = Path(search_executable() or "missing-stockfish")
    missing = [str(p) for p in sources.values() if not p.is_file()]
    if missing:
        raise FileNotFoundError("Run start.py --five-engines first. Missing: " + ", ".join(missing))
    with ZipFile(out, "x") as package:
        package.writestr("__main__.py", MAIN)
        for name, path in sources.items():
            package.write(path, name)
    print(out, out.stat().st_size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("Beatrice-8.2.pyz"))
    build(parser.parse_args().out)
