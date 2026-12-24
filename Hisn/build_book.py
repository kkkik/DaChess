"""Generate a deterministic short-clock repertoire with a local Stockfish."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from queue import Queue

import chess
import chess.engine

from hisn import ROOT, executable

# Seed common opening families. Expand along the principal variations rather
# than storing unverified moves from the tail of one deep search.
LINES = """
e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6
e4 e5 Nf3 Nc6 Bc4 Bc5 c3
e4 e5 Nf3 Nf6 Nxe5 d6
e4 e5 Nf3 Nc6 d4 exd4
e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3
e4 c5 Nf3 Nc6 d4 cxd4
e4 c5 Nf3 e6 d4 cxd4
e4 c5 c3
e4 c6 d4 d5 e5 Bf5
e4 e6 d4 d5 Nc3 Bb4
e4 d5 exd5 Qxd5
e4 d6 d4 Nf6
e4 g6 d4
e4 Nf6 e5
d4 Nf6 c4 e6 Nc3 Bb4
d4 Nf6 c4 g6 Nc3 Bg7
d4 d5 c4 e6 Nc3 Nf6
d4 d5 c4 c6 Nf3 Nf6
d4 d5 Bf4 Nf6
d4 Nf6 Bf4 d5
d4 f5
d4 e6
d4 d5 c4 dxc4
c4 e5 Nc3 Nf6
c4 c5 Nf3
c4 Nf6 Nc3
Nf3 d5 g3
Nf3 Nf6 c4
g3 d5
b3
f4
Nc3
"""


def generate(workers, nodes, out):
    engines = Queue()
    positions = {}
    for line in LINES.strip().splitlines():
        board = chess.Board()
        positions[board.epd()] = board.copy()
        for token in line.split():
            board.push_san(token)
            positions.setdefault(board.epd(), board.copy())

    def analyse(b):
        engine = engines.get()
        try:
            info = engine.analyse(b, chess.engine.Limit(nodes=nodes), game=object())
            return {
                "pv": [m.uci() for m in info["pv"][:4]],
                "depth": info["depth"],
                "cp": info["score"].pov(b.turn).score(),
                "nodes": info["nodes"],
            }
        finally:
            engines.put(engine)

    with ExitStack() as stack:
        for _ in range(workers):
            engine = stack.enter_context(chess.engine.SimpleEngine.popen_uci(executable()))
            engine.configure({"Threads": 1, "Hash": 64})
            engines.put(engine)
        pool = stack.enter_context(ThreadPoolExecutor(workers))
        entries = {}
        pending = list(positions.values())
        for stage in range(2):
            expansion = []
            for b, result in zip(pending, pool.map(analyse, pending)):
                entries[b.epd()] = result
                if len(entries) % 10 == 0:
                    print(len(entries), "positions", flush=True)
                if not stage and b.ply() <= 3:
                    copy = b.copy()
                    for move in result["pv"][:3]:
                        copy.push_uci(move)
                        if copy.epd() not in positions:
                            positions[copy.epd()] = copy.copy()
                            expansion.append(copy.copy())
            pending = expansion
        data = {"engine": engine.id["name"], "target_nodes": nodes, "entries": entries}
        with out.open("x", encoding="utf-8") as f:
            json.dump(data, f, sort_keys=True, indent=2)
            f.write("\n")
        print(len(entries), "total positions", sum(x["nodes"] for x in entries.values()), "nodes")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--nodes", type=int, default=1500000)
    p.add_argument("--out", default="repertoire.json")
    args = p.parse_args()
    if not 1 <= args.workers <= 16 or args.nodes < 1000:
        p.error("Use 1–16 workers and at least 1,000 nodes")
    generate(args.workers, args.nodes, ROOT / args.out)
