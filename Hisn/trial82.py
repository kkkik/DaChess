"""Paired short-clock test against Stockfish 19. Record every result."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess.syzygy

import tables
from clock_match import pair
from hisn import ROOT
from series import settings, start_board

POSITIONS = [
    ("Initial", ""),
    ("Open game", "e4 e5 Nf3 Nc6"),
    ("Sicilian", "e4 c5 Nf3 d6"),
    ("Caro-Kann", "e4 c6 d4 d5"),
    ("French", "e4 e6 d4 d5"),
    ("Scandinavian", "e4 d5"),
    ("Queen's Gambit", "d4 d5 c4"),
    ("Indian", "d4 Nf6 c4 e6"),
    ("King's Indian", "d4 Nf6 c4 g6"),
    ("English", "c4 e5"),
    ("Reti", "Nf3 d5"),
    ("Dutch", "d4 f5"),
]


def play(i):
    title, line = POSITIONS[i]
    args = settings("stockfish", title)
    args.seconds = 4
    args.inc = 0.06
    args.book = True
    return pair(args, line, i)


def run(out):
    if not (ROOT / "branches.json").is_file():
        raise FileNotFoundError("Missing new repertoire")
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as t:
        if tables.coverage(t) != 5:
            raise RuntimeError("Run five.py")
    if len({start_board(s).epd() for _, s in POSITIONS}) != len(POSITIONS):
        raise ValueError("Duplicate")
    with out.open("x", encoding="utf-8") as f, ThreadPoolExecutor(6) as pool:
        for i, group in enumerate(pool.map(play, range(len(POSITIONS)))):
            if i:
                f.write("\n")
            f.write("\n\n".join(group) + "\n")
            f.flush()


if __name__ == "__main__":
    run(Path(sys.argv[1]))
