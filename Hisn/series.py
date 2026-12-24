"""Interleaved, equal-resource mini matches. No books, strength limits or pondering."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import SimpleNamespace

import chess
import chess.syzygy

import partners
import tables
from clock_match import pair
from hisn import VERSION, executable

# Same openings and reverse colors against each engine. Each side is given
# the position and full history before either clock starts.
LINES = [
    ("Initial position", ""),
    ("Sicilian Najdorf", "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6 Be3 e5 Nb3 Be6 f3 h5"),
    ("King's Indian", "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7 b4 Nh5"),
    ("Scotch Gambit", "e4 e5 Nf3 Nc6 d4 exd4 Bc4 Nf6 e5 d5 Bb5 Ne4 Nxd4 Bc5"),
    ("French Winawer", "e4 e6 d4 d5 Nc3 Bb4 e5 c5 a3 Bxc3+ bxc3 Ne7 Qg4 Qc7 Qxg7 Rg8 Qxh7 cxd4"),
    ("Slav", "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5 Ne5 e6 f3 Bb4 e4 Bxe4"),
    ("Ruy Lopez", "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O h3 Na5"),
    ("Grunfeld", "d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5 e4 Nxc3 bxc3 Bg7 Bc4 c5 Ne2 Nc6"),
    ("Caro-Kann", "e4 c6 d4 d5 Nd2 dxe4 Nxe4 Nf6 Nxf6+ exf6 c3 Bd6 Bd3 O-O"),
    ("Nimzo-Indian", "d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O Bd3 d5 Nf3 c5 O-O Nc6 a3 Bxc3 bxc3 dxc4"),
    ("English", "c4 e5 Nc3 Nf6 Nf3 Nc6 g3 d5 cxd5 Nxd5 Bg2 Nb6 O-O Be7"),
    ("Vienna Gambit", "e4 e5 Nc3 Nf6 f4 d5 fxe5 Nxe4 Qf3 Nc6 Bb5 Be6"),
    ("Benko Gambit", "d4 Nf6 c4 c5 d5 b5 cxb5 a6 bxa6 Bxa6 Nc3 d6 e4 Bxf1 Kxf1 g6"),
    ("Sicilian Dragon", "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 Bc4 Bd7"),
    ("Queen's Gambit", "d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7 e3 O-O Nf3 h6 Bh4 b6 cxd5 Nxd5"),
    ("Italian Game", "e4 e5 Nf3 Nc6 Bc4 Bc5 d3 Nf6 c3 O-O O-O d6 Re1 a6 Bb3 Ba7"),
]
RIVALS = {
    "stockfish": "Stockfish 19",
    "plentychess": "PlentyChess 8.0.0",
    "reckless": "Reckless 0.9.0",
}
SECONDS = 5
INC = 0.08


def start_board(line):
    b = chess.Board()
    for san in line.split():
        b.push_san(san)
    return b


def settings(rival, title):
    return SimpleNamespace(
        coverage=5,
        seconds=SECONDS,
        inc=INC,
        threads=1,
        version=VERSION,
        book=False,
        opponent=executable() if rival == "stockfish" else str(partners.executable(rival)),
        expected=RIVALS[rival],
        title=title,
    )


def run(out, workers):
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
        if tables.coverage(tb) != 5:
            raise RuntimeError("Run five.py before this benchmark")
    if len({start_board(line).epd() for _, line in LINES}) != len(LINES):
        raise ValueError("Repeated position")
    out.mkdir(parents=True, exist_ok=False)
    parts = out / "pairs"
    parts.mkdir()
    with ThreadPoolExecutor(workers) as pool:
        tasks = {}
        for i, (title, line) in enumerate(LINES):
            for rival in RIVALS:
                tasks[pool.submit(pair, settings(rival, title), line, i)] = (
                    parts / f"{rival}-{i:02}.pgn"
                )
        for future in as_completed(tasks):
            records = future.result()
            tasks[future].write_text("\n\n".join(records) + "\n", encoding="utf-8")
    for rival in RIVALS:
        content = "\n".join(
            p.read_text(encoding="utf-8") for p in sorted(parts.glob(rival + "-*.pgn"))
        )
        (out / (rival + ".pgn")).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("series-run"))
    p.add_argument("--workers", type=int, choices=range(1, 9), default=6)
    args = p.parse_args()
    run(args.out, args.workers)
