"""Explore common lines against short searches with both colors. No test PGNs."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from queue import Queue

import chess
import chess.engine

from build_book import LINES
from hisn import ROOT, executable, search_executable


def build(workers, out, plies):
    book = {}
    for name in ("repertoire.json", "trio.json"):
        book.update(json.loads((ROOT / name).read_text(encoding="utf-8"))["entries"])
    engines = Queue()

    def branch(task):
        seed, color = task
        b = chess.Board()
        for san in seed.split():
            b.push_san(san)
        main, rival = engines.get()
        records = {}
        try:
            for _ in range(plies):
                key = b.epd()
                if b.is_game_over(claim_draw=True):
                    break
                if b.turn != color:
                    result = rival.analyse(b, chess.engine.Limit(nodes=125000), game=object())
                    move = result["pv"][0]
                elif key in book:
                    move = b.parse_uci(book[key]["pv"][0])
                else:
                    result = main.analyse(b, chess.engine.Limit(nodes=2000000), game=object())
                    move = result["pv"][0]
                    score = result["score"].pov(b.turn).score()
                    if result["depth"] >= 16 and score is not None:
                        records[key] = {
                            "depth": result["depth"],
                            "nodes": result["nodes"],
                            "cp": score,
                            "pv": [m.uci() for m in result["pv"][:4]],
                        }
                b.push(move)
            return records
        finally:
            engines.put((main, rival))

    with ExitStack() as stack:
        for _ in range(workers):
            pair = [
                stack.enter_context(chess.engine.SimpleEngine.popen_uci(path))
                for path in (search_executable(), executable())
            ]
            for engine in pair:
                engine.configure({"Threads": 1, "Hash": 32})
            engines.put(pair)
        pool = stack.enter_context(ThreadPoolExecutor(workers))
        tasks = [(line, color) for line in LINES.strip().splitlines() for color in [True, False]]
        entries = {}
        for i, result in enumerate(pool.map(branch, tasks), 1):
            entries.update(result)
            print(i, len(entries), flush=True)
        with out.open("x", encoding="utf-8") as f:
            json.dump(
                {"engines": [e.id["name"] for e in pair], "plies": plies, "entries": entries},
                f,
                sort_keys=True,
                indent=2,
            )
            f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("continuations.json"))
    p.add_argument("--plies", type=int, choices=range(2, 21), default=8)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=2)
    args = p.parse_args()
    build(args.workers, args.out, args.plies)
