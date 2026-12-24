"""Reproducible single-move five-piece test. Count preserved outcomes, not wins."""

import argparse
import csv
import os
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

import chess.engine
import chess.syzygy

import tables
from endgame_test import outcome, sample
from hisn import ROOT, executable, search_executable

MATERIAL = ["RPr", "PPp", "BPn", "NPb", "RPp", "QBq", "QPq", "BNp", "BPb", "NPn", "RPb", "QPr"]
COLUMNS = ["hisn5", "dev_plain", "sf19_plain", "sf19_tables"]


def grade(b, m, tb):
    child = b.copy()
    child.push(m)
    return -outcome(tb, child)


def run(path, count, nodes):
    current = ["hisn71", *COLUMNS[1:]]
    with ExitStack() as stack:
        tb = stack.enter_context(chess.syzygy.open_tablebase(str(tables.DIRECTORY)))
        if tables.coverage(tb) != 5:
            raise RuntimeError("Run five.py before auditing")
        engines = []
        for name, cmd in zip(
            current,
            [
                [sys.executable, str(ROOT / "hisn.py")],
                search_executable(),
                executable(),
                executable(),
            ],
        ):
            e = stack.enter_context(
                chess.engine.SimpleEngine.popen_uci(cmd, env={**os.environ, "HISN_CLOCK_ONLY": "1"})
            )
            options = {"Threads": 1, "Hash": 16}
            if name.endswith("_tables") or name == "hisn71":
                options["SyzygyPath"] = str(tables.DIRECTORY)
            if name.startswith("sf19") and e.id["name"] != "Stockfish 19":
                raise RuntimeError(e.id)
            if (
                name in ("hisn71", "dev_plain")
                and "Stockfish dev-20261223-2f24354c" not in e.id["name"]
            ):
                raise RuntimeError(e.id)
            e.configure(options)
            e.ping()
            print(name, e.id["name"], flush=True)
            engines.append(e)
        file = stack.enter_context(path.open("x", encoding="utf-8", newline=""))
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["fen", "wdl", "nodes", *current])
        for i, (b, value, labels) in enumerate(sample(tb, count, MATERIAL), 1):
            moves = [e.play(b, chess.engine.Limit(nodes=nodes), game=i).move for e in engines]
            assert all(m in labels for m in moves)
            writer.writerow([b.fen(), value, nodes, *[m.uci() for m in moves]])
            if i % count == 0:
                file.flush()
                print(i, flush=True)
    verify(path)


def verify(path, columns=COLUMNS):
    results = Counter()
    total = 0
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb, path.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
        if rows and columns == COLUMNS:
            for key in ("hisn71", "hisn6"):
                if key in rows[0]:
                    columns = [key, *COLUMNS[1:]]
                    break
        assert len(rows) > 0 and len(rows) % len(MATERIAL) == 0
        for row, (b, value, labels) in zip(
            rows, sample(tb, len(rows) // len(MATERIAL), MATERIAL), strict=True
        ):
            assert b.fen() == row["fen"] and value == int(row["wdl"])
            total += 1
            for player in columns:
                move = b.parse_uci(row[player])
                assert grade(b, move, tb) == labels[move]
                results[player] += labels[move] == value
    print(total, dict(results))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("five.csv"))
    p.add_argument("--count", type=int, default=25)
    p.add_argument("--nodes", type=int, default=10000)
    p.add_argument("--verify", type=Path)
    p.add_argument("--prior", action="store_true")
    args = p.parse_args()
    if args.verify:
        verify(args.verify, ["hisn4"] if args.prior else COLUMNS)
    elif min(args.nodes, args.count) > 0:
        run(args.out, args.count, args.nodes)
    else:
        p.error("Supply positive search limits")
