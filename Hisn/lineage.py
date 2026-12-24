"""Reconcile conflicting moves from the recorded Hisn 1 through 6 games."""

import argparse
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from queue import Queue

import chess
import chess.engine
import chess.pgn

from hisn import ROOT, search_executable

SOURCES = (
    "stockfish19",
    "v1",
    "fusion",
    "fusion-extra",
    "fusion-gambits",
    "v4-main",
    "v4-extra",
    "v4-gambits",
    "v5-control",
    "v5-fresh",
    "v6-trial",
)
OLDER = ("repertoire", "trio", "continuations", "lessons", "defense")


def votes():
    seen = defaultdict(set)
    covered = set()
    for book in OLDER:
        covered.update(json.loads((ROOT / (book + ".json")).read_text(encoding="utf-8"))["entries"])
    paths = [ROOT / "results.pgn", *[ROOT / "benchmarks" / (s + ".pgn") for s in SOURCES]]
    games = 0
    for path in paths:
        with path.open(encoding="utf-8") as stream:
            while game := chess.pgn.read_game(stream):
                if game.errors:
                    raise ValueError(path)
                games += 1
                b = game.board()
                for n in game.mainline():
                    if b.ply() >= 36:
                        break
                    player = game.headers["White" if b.turn else "Black"].split("+")[0].strip()
                    if (
                        b.ply() >= 6
                        and player.startswith("Hisn ")
                        and (n.emt() is not None or path.name == "results.pgn")
                        and b.epd() not in covered
                    ):
                        seen[b.epd()].add((player.split()[1], n.move.uci()))
                    b.push(n.move)
    joint = {key: sorted(items) for key, items in seen.items() if len({m for _, m in items}) > 1}
    return games, joint


def build(workers, out):
    games, choices = votes()
    print(
        games, len(choices), sorted({a for items in choices.values() for a, m in items}), flush=True
    )
    engines = Queue()

    def reconcile(key):
        engine = engines.get()
        try:
            b = chess.Board(key)
            candidates = {m for _, m in choices[key]}
            fresh = engine.analyse(b, chess.engine.Limit(nodes=1700000), game=object())
            choice = fresh["pv"][0]
            candidates.add(choice.uci())
            # A clean transposition table and an equal multi-PV check, including
            # a new alternative when the open search disagrees with all releases.
            lines = engine.analyse(
                b,
                chess.engine.Limit(nodes=1800000),
                game=object(),
                root_moves=[b.parse_uci(m) for m in sorted(candidates)],
                multipv=len(candidates),
            )
            scores = {p["pv"][0].uci(): p["score"].pov(b.turn).score() for p in lines}
            accepted = (
                len(scores) == len(candidates)
                and lines[0]["pv"][0] == choice
                and fresh["depth"] >= 16
                and all(type(v) is int for v in scores.values())
                and not any(p.get("lowerbound") or p.get("upperbound") for p in lines)
            )
            return {
                "versions": choices[key],
                "scores": scores,
                "verified": accepted,
                "depth": fresh["depth"],
                "pv": [m.uci() for m in fresh["pv"][:4]],
                "cp": scores.get(choice.uci()),
                "nodes": fresh["nodes"],
            }
        finally:
            engines.put(engine)

    with ExitStack() as stack:
        for _ in range(workers):
            e = stack.enter_context(chess.engine.SimpleEngine.popen_uci(search_executable()))
            e.configure({"Threads": 1, "Hash": 32})
            engines.put(e)
        pool = stack.enter_context(ThreadPoolExecutor(workers))
        entries = {}
        rejected = {}
        for i, (key, rec) in enumerate(zip(choices, pool.map(reconcile, choices)), 1):
            (entries if rec["verified"] else rejected)[key] = rec
            print(i, len(entries), flush=True)
        with out.open("x", encoding="utf-8") as f:
            json.dump(
                {"engine": e.id["name"], "games": games, "entries": entries, "rejected": rejected},
                f,
                indent=2,
                sort_keys=True,
            )
            f.write("\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, choices=range(1, 9), default=2)
    p.add_argument("--out", type=Path, default=Path("lineage.json"))
    args = p.parse_args()
    build(args.workers, args.out)
