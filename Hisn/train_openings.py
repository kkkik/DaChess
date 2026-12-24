"""Prepare a short-clock book from independent principal variations, off the clock."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from queue import Queue

import chess
import chess.engine

import partners

ROOT = Path(__file__).resolve().parent


def seeds():
    old = json.loads((ROOT / "repertoire.json").read_text(encoding="utf-8"))["entries"]
    new = {}
    # Cover every legal first move, plus two plies beyond shallow book lines.
    start = chess.Board()
    for move in start.legal_moves:
        b = start.copy()
        b.push(move)
        new[b.epd()] = b
    for fen, item in old.items():
        b = chess.Board(fen)
        if b.occupied.bit_count() < 31:
            continue
        for code in item["pv"][:2]:
            b.push_uci(code)
            if b.epd() not in old:
                new[b.epd()] = b.copy(stack=False)
    return [b for fen, b in new.items() if fen not in old]


def analyse(engine, b, nodes, roots=None):
    return engine.analyse(b, chess.engine.Limit(nodes=nodes), root_moves=roots, game=object())


def train(workers, out):
    pool = Queue()

    def work(board):
        engines = pool.get()
        try:
            main, *advisers = engines
            alts = [analyse(e, board, 350000)["pv"][0] for e in advisers]
            result = analyse(main, board, 1500000)
            base = result["pv"][0]
            if alts[0] == alts[1] and base != alts[0]:
                result = analyse(main, board, 2400000, [base, alts[0]])
            return {
                "pv": [m.uci() for m in result["pv"][:4]],
                "depth": result["depth"],
                "nodes": result["nodes"],
                "cp": result["score"].pov(board.turn).score(),
                "proposals": [m.uci() for m in [base, *alts]],
            }
        finally:
            pool.put(engines)

    with ExitStack() as stack:
        for _ in range(workers):
            engines = []
            for name in ("stockfish-dev", "plentychess", "reckless"):
                e = stack.enter_context(
                    chess.engine.SimpleEngine.popen_uci(str(partners.executable(name)))
                )
                e.configure({"Threads": 1, "Hash": 32})
                engines.append(e)
            pool.put(engines)
        queue = stack.enter_context(ThreadPoolExecutor(workers))
        bs = seeds()
        data = {"engines": [e.id["name"] for e in engines], "entries": {}}
        print("positions", len(bs), flush=True)
        for i, (b, record) in enumerate(zip(bs, queue.map(work, bs)), 1):
            if type(record["cp"]) is int and record["depth"] >= 16:
                data["entries"][b.epd()] = record
            if i % 10 == 0:
                print(i, flush=True)
        with out.open("x", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
            f.write("\n")
        print("saved", len(data["entries"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--out", type=Path, default=Path("prepared.json"))
    args = parser.parse_args()
    train(args.workers, args.out)
