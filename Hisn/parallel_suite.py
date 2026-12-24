"""Run a fixed paired test against Stockfish 19 with the current or previous Hisn."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess.syzygy

import tables
from clock_match import pair
from hisn import ROOT, VERSION

SUITE = [
    "",
    "d4 Nf6 c4 g6",
    "e4 c5 Nf3 d6",
    "c4 e5 Nc3 Nf6",
    "e4 e5 Nf3 Nc6 Bb5 Nf6 O-O Nxe4 d4 Nd6 Bxc6 dxc6 dxe5 Nf5",
    "d4 d5 c4 e6 Nc3 Nf6 cxd5 exd5 Bg5 c6 e3 Be7 Bd3 Nbd7",
    "e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 g6 c4 Bg7 Be3 Nf6 Nc3 O-O",
    "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 a3 Nh6",
    "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 d5 Bb5 Ne4",
    "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 f3 O-O Be3 e5 d5 Nh5",
    "d4 Nf6 c4 e6 Nf3 b6 g3 Ba6 b3 Bb4+ Bd2 Be7 Bg2 c6",
    "e4 c5 Nf3 e6 d4 cxd4 Nxd4 Nc6 Nc3 Qc7 Be3 a6 Qd2 Nf6 O-O-O Bb4",
    "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7",
    "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5 e3 e6 Bxc4 Bb4",
    "e4 c6 d4 d5 e5 Bf5 Nc3 e6 g4 Bg6 Nge2 c5 h4 h5",
    "e4 c5 Nc3 Nc6 f4 g6 Nf3 Bg7 Bb5 Nd4 O-O e6",
]


def run(args):
    args.seconds = 4
    args.inc = 0.06
    args.threads = 2
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
        args.coverage = tables.coverage(tb)
    if args.coverage != 5:
        raise RuntimeError("Run five.py first")
    for line in SUITE:
        b = chess.Board()
        for token in line.split():
            b.push_san(token)
    args.version = "5.0" if args.previous else VERSION
    args.script = args.previous.resolve() if args.previous else ROOT / "hisn.py"
    with args.out.open("x", encoding="utf-8") as f, ThreadPoolExecutor(args.workers) as pool:
        tasks = [pool.submit(pair, args, opening, i) for i, opening in enumerate(SUITE)]
        for i, task in enumerate(tasks):
            if i:
                f.write("\n")
            f.write("\n\n".join(task.result()) + "\n")
            f.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4, choices=range(1, 5))
    run(p.parse_args())
