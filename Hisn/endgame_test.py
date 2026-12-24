"""Measure single-move WDL preservation on a seeded, independently sampled set."""

import argparse
import csv
import random
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

import chess
import chess.engine
import chess.syzygy

import tables
from hisn import ROOT, executable

# No position is selected based on any engine's move. Avoid trivial positions
# in which all legal moves preserve the result or all of them lose.
MATERIAL = ["Qp", "Rp", "Bp", "Np", "Pp", "Qr", "Qb", "Rn", "Rb", "RP", "NP", "BP"]
SEED = 1729


def outcome(tb, board):
    if board.is_checkmate():
        return -2
    if board.is_game_over():
        return 0
    value = tb.probe_wdl(board)
    return value if abs(value) == 2 else 0


def sample(tb, count, materials=MATERIAL):
    rng = random.Random(SEED)
    seen = set()
    for material in materials:
        n = 0
        while n < count:
            b = chess.Board(None)
            b.turn = bool(rng.getrandbits(1))
            for sq, symbol in zip(rng.sample(range(64), 2 + len(material)), "Kk" + material):
                b.set_piece_at(sq, chess.Piece.from_symbol(symbol))
            if not b.is_valid() or b.is_game_over() or b.epd() in seen:
                continue
            value = outcome(tb, b)
            if value < 0:
                continue
            labels = {}
            for m in list(b.legal_moves):
                b.push(m)
                labels[m] = -outcome(tb, b)
                b.pop()
            if min(labels.values()) == max(labels.values()) or max(labels.values()) != value:
                continue
            seen.add(b.epd())
            n += 1
            yield b, value, labels


def run(args):
    with ExitStack() as stack:
        tb = stack.enter_context(chess.syzygy.open_tablebase(str(tables.DIRECTORY)))
        engines = {}
        for name, cmd in [
            ("hisn71", [sys.executable, str(ROOT / "hisn.py")]),
            ("hisn1", [sys.executable, args.previous]),
            ("sf", executable()),
            ("sf_tables", executable()),
        ]:
            e = stack.enter_context(chess.engine.SimpleEngine.popen_uci(cmd))
            if "Stockfish" not in e.id["name"]:
                raise RuntimeError(e.id)
            e.configure({"Threads": 1, "Hash": 16})
            if name == "sf_tables":
                e.configure({"SyzygyPath": str(tables.DIRECTORY)})
            e.ping()
            engines[name] = e
        f = stack.enter_context(Path(args.out).open("x", encoding="utf-8", newline=""))
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["fen", "wdl", *[col for name in engines for col in (name, name + "_wdl")]])
        hits = Counter()
        for i, (b, value, labels) in enumerate(sample(tb, args.count), 1):
            row = [b.fen(), value]
            for name, e in engines.items():
                result = e.play(b, chess.engine.Limit(nodes=args.nodes), game=i)
                move = result.move
                row.extend([move.uci(), labels[move]])
                hits[name] += int(labels[move] == value)
            writer.writerow(row)
            if i % args.count == 0:
                f.flush()
                print(i, dict(hits), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True, help="Hisn 1.0 script, without SyzygyPath")
    parser.add_argument("--out", default="endgames.csv")
    parser.add_argument("--nodes", type=int, default=10000)
    parser.add_argument("--count", type=int, default=25, help="Number per material class")
    opts = parser.parse_args()
    if opts.nodes <= 0 or opts.count <= 0 or not tables.available():
        parser.error("Install the tables first and use positive limits")
    run(opts)
