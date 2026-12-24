"""Compare 8.1 decisions with and without the three extra rook endgame classes."""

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
from hisn import ROOT

MATERIAL = ("RBrb", "RBrn", "RNrn")


def run(out):
    correct = Counter()
    with ExitStack() as stack:
        tb = stack.enter_context(chess.syzygy.open_tablebase(str(tables.DIRECTORY)))
        if six_tables.attach(tb) != 10:
            raise RuntimeError("Install the six-piece set first")
        engines = []
        for cap in ("5", "6"):
            e = stack.enter_context(
                chess.engine.SimpleEngine.popen_uci(
                    [sys.executable, str(ROOT / "hisn.py")],
                    env={**os.environ, "HISN_TABLE_LIMIT": cap, "HISN_CLOCK_ONLY": "1"},
                )
            )
            e.configure({"Threads": 1, "Hash": 16, "OwnBook": False})
            engines.append(e)
        stream = stack.enter_context(out.open("x", encoding="utf-8", newline=""))
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["fen", "wdl", "five", "six", "five_wdl", "six_wdl"])
        for i, (b, wdl, labels) in enumerate(sample(tb, 50, MATERIAL), 1):
            moves = [e.play(b, chess.engine.Limit(nodes=500), game=i).move for e in engines]
            values = [labels[m] for m in moves]
            for j, value in enumerate(values):
                correct[j] += value == wdl
            writer.writerow([b.fen(), wdl, *[m.uci() for m in moves], *values])
            if i % 25 == 0:
                print(i, correct, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
