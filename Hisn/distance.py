"""Audit every recorded rook ending and measure fastest winning conversions."""

import csv
from collections import Counter
from pathlib import Path

import chess.syzygy

import six_tables
import tables
from endgame_test import outcome


def audit(path):
    counts = Counter()
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb, path.open() as f:
        if six_tables.attach(tb) != len(six_tables.CLASSES):
            raise RuntimeError("Run six_tables.py first")
        for row in csv.DictReader(f):
            b = chess.Board(row["fen"])
            if outcome(tb, b) != int(row["wdl"]):
                raise ValueError("Bad tablebase label")
            counts["cases"] += 1
            distances = {}
            for m in list(b.legal_moves):
                zero = b.is_zeroing(m)
                b.push(m)
                if outcome(tb, b) == -2:
                    distances[m] = 1 if zero or b.is_checkmate() else 1 + abs(tb.probe_dtz(b))
                b.pop()
            if distances:
                counts["wins"] += 1
            for key in ("five", "six"):
                m = b.parse_uci(row[key])
                b.push(m)
                value = -outcome(tb, b)
                if value != int(row[key + "_wdl"]):
                    raise ValueError("Incorrect move label")
                b.pop()
                counts[key + "_correct"] += value == int(row["wdl"])
                if distances:
                    counts[key + "_shortest"] += distances.get(m) == min(distances.values())
    return dict(counts)


if __name__ == "__main__":
    print(audit(Path(__file__).parent / "benchmarks" / "8.1" / "rooks.csv"))
