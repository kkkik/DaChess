"""Check six-piece decisions against the full local reference for each sampled class."""

import argparse
import csv
import os
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

import chess.engine
import chess.syzygy

import six_tables
import tables
from endgame_test import sample
from hisn import ROOT, VERSION, executable

MATERIAL = ["BBbb", "BBbn", "BBnn", "BNbn", "BNnn", "NNnn", "RRrr"]
COLUMNS = ("hisn5", "hisn81", "sf19_five", "sf19_six")


def positions(tb):
    if six_tables.attach(tb) < len(MATERIAL):
        raise RuntimeError("Install the original seven classes using six_tables.py")
    return sample(tb, 25, MATERIAL)


def run(path, previous):
    with ExitStack() as stack:
        tb = stack.enter_context(chess.syzygy.open_tablebase(str(tables.DIRECTORY)))
        engines = []
        for name, cmd in zip(
            COLUMNS,
            [
                [sys.executable, str(previous)],
                [sys.executable, str(ROOT / "hisn.py")],
                executable(),
                executable(),
            ],
            strict=True,
        ):
            e = stack.enter_context(
                chess.engine.SimpleEngine.popen_uci(
                    cmd, env={**os.environ, "HISN_CLOCK_ONLY": "1", "HISN_TABLE_LIMIT": "6"}
                )
            )
            expected = (
                f"Hisn {VERSION if name == 'hisn81' else '5.0'} + Stockfish dev-20261223-2f24354c"
                if name.startswith("hisn")
                else "Stockfish 19"
            )
            if e.id["name"] != expected:
                raise RuntimeError(e.id)
            folders = [tables.DIRECTORY]
            if name == "sf19_six":
                folders.append(six_tables.FOLDER)
            e.configure(
                {"Threads": 1, "Hash": 16, "SyzygyPath": os.pathsep.join(map(str, folders))}
            )
            e.ping()
            engines.append(e)
        f = stack.enter_context(path.open("x", encoding="utf-8", newline=""))
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["fen", "wdl", "nodes", *COLUMNS])
        for i, (b, value, labels) in enumerate(positions(tb), 1):
            moves = [e.play(b, chess.engine.Limit(nodes=500), game=i).move for e in engines]
            assert all(m in labels for m in moves)
            writer.writerow([b.fen(), value, 500, *[m.uci() for m in moves]])
            if i % 25 == 0:
                print(i, flush=True)
                f.flush()
    verify(path)


def verify(path):
    correct = Counter()
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb, path.open(encoding="utf-8") as f:
        for row, (b, value, labels) in zip(csv.DictReader(f), positions(tb), strict=True):
            assert b.fen() == row["fen"] and value == int(row["wdl"]) and int(row["nodes"]) == 500
            columns = (
                "hisn5",
                next(k for k in ("hisn81", "hisn71", "hisn6") if k in row),
                *COLUMNS[2:],
            )
            for player in columns:
                correct[player] += labels[b.parse_uci(row[player])] == value
    print(len(MATERIAL) * 25, dict(correct))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path)
    p.add_argument("--out", type=Path, default=Path("six.csv"))
    p.add_argument("--verify", type=Path)
    args = p.parse_args()
    if args.verify:
        verify(args.verify)
    elif args.previous:
        run(args.out, args.previous)
    else:
        p.error("Supply --previous with the path to version 5 or --verify and a CSV file")
