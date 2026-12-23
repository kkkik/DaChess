"""Replay the same five-man sample with the previous release and its four-man tables."""

import argparse
import csv
import os
import sys
from pathlib import Path

import chess.engine
import chess.syzygy

import tables
from audit_five import MATERIAL, verify
from endgame_test import sample


def compare(script, out, nodes):
    previous = script.parent / "bin" / "syzygy4"
    if not tables.available(previous) or any(len(p.stem) > 5 for p in previous.glob("*.rtbw")):
        raise ValueError("Install just the original three- and four-piece tables for Hisn 4.0")
    with (
        chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb,
        chess.engine.SimpleEngine.popen_uci(
            [sys.executable, str(script)], env={**os.environ, "HISN_CLOCK_ONLY": "1"}
        ) as engine,
    ):
        if tables.coverage(tb) != 5 or not engine.id["name"].startswith(
            "Hisn 4.0 + Stockfish dev-20261223-2f24354c"
        ):
            raise ValueError("Check engine and table versions")
        engine.configure({"Threads": 1, "Hash": 16, "SyzygyPath": str(previous.resolve())})
        engine.ping()
        with out.open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["fen", "wdl", "nodes", "hisn4"])
            for i, (b, value, labels) in enumerate(sample(tb, 25, MATERIAL), 1):
                move = engine.play(b, chess.engine.Limit(nodes=nodes), game=i).move
                assert move in labels
                writer.writerow([b.fen(), value, nodes, move.uci()])
    verify(out, ["hisn4"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--previous", type=Path, required=True)
    p.add_argument("--nodes", type=int, default=10000)
    p.add_argument("--out", type=Path, default=Path("prior.csv"))
    args = p.parse_args()
    compare(args.previous, args.out, args.nodes)
