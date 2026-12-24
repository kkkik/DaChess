"""Expand the opening repertoire against multiple plausible opponent replies."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from queue import Queue

import chess
import chess.engine

from build_book import LINES
from hisn import ROOT, executable, search_executable


def build(out):
    known = {}
    for label in (
        "repertoire",
        "trio",
        "continuations",
        "lineage",
        "consensus",
        "lessons",
        "defense",
    ):
        known.update(json.loads((ROOT / (label + ".json")).read_text())["entries"])
    pool = Queue()

    def analyse(task):
        b, expand = task
        main, opponent = pool.get()
        try:
            if expand:
                lines = opponent.analyse(
                    b, chess.engine.Limit(nodes=180000), game=object(), multipv=4
                )
                children = []
                for line in lines:
                    c = b.copy()
                    c.push(line["pv"][0])
                    children.append(c)
                return children
            result = main.analyse(b, chess.engine.Limit(nodes=2200000), game=object())
            score = result["score"].pov(b.turn).score()
            if result["depth"] < 16 or score is None:
                return None
            return {
                "pv": [m.uci() for m in result["pv"][:6]],
                "depth": result["depth"],
                "cp": score,
                "nodes": result["nodes"],
            }
        finally:
            pool.put((main, opponent))

    seeds = []
    for line in LINES.strip().splitlines():
        b = chess.Board()
        for token in line.split():
            b.push_san(token)
        for _ in range(2):
            if b.epd() not in known:
                break
            b.push_uci(known[b.epd()]["pv"][0])
        seeds.append(b)
    with ExitStack() as stack:
        for _ in range(6):
            pair = [
                stack.enter_context(chess.engine.SimpleEngine.popen_uci(path))
                for path in [search_executable(), executable()]
            ]
            for e in pair:
                e.configure({"Threads": 1, "Hash": 32})
            pool.put(pair)
        workers = stack.enter_context(ThreadPoolExecutor(6))
        new = {}
        for group in workers.map(analyse, [(b, True) for b in seeds]):
            for b in group:
                if b.epd() not in known:
                    new[b.epd()] = b
        print(len(new), flush=True)
        items = {}
        for key, row in zip(
            new, workers.map(analyse, [(b, False) for b in new.values()]), strict=True
        ):
            if row:
                items[key] = row
            if len(items) % 10 == 0:
                print(len(items), flush=True)
        with out.open("x", encoding="utf-8") as f:
            json.dump(
                {"engines": [e.id["name"] for e in pair], "entries": items},
                f,
                indent=2,
                sort_keys=True,
            )
            f.write("\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
