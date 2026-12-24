"""Independently compare every switched decision with the original proposal."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess.engine
import chess.pgn

from hisn import executable
from strength import FOLDER, evaluate


def review(item):
    number, position, primary, played = item
    with chess.engine.SimpleEngine.popen_uci(executable()) as ref:
        if ref.id["name"] != "Stockfish 19":
            raise ValueError(ref.id)
        ref.configure({"Threads": 1, "Hash": 64})
        lines = ref.analyse(
            position, chess.engine.Limit(nodes=2500000), multipv=2, root_moves=[primary, played]
        )
    scores = {
        line["pv"][0]: line["score"].pov(position.turn).score(mate_score=10000) for line in lines
    }
    return {
        "round": number,
        "ply": position.ply() + 1,
        "original": primary.uci(),
        "selected": played.uci(),
        "reference_cp": scores[primary],
        "selected_cp": scores[played],
        "delta_cp": scores[played] - scores[primary],
    }


def audit(path, workers):
    stats = evaluate(path)
    cases = []
    with path.open(encoding="utf-8") as f:
        while g := chess.pgn.read_game(f):
            b = g.board()
            for n in g.mainline():
                if "Hisn fusion " in n.comment:
                    move = b.parse_uci(n.comment.split("Hisn fusion ")[1].split()[0])
                    if n.move != move:
                        cases.append((int(g.headers["Round"]), b.copy(), move, n.move))
                b.push(n.move)
    if len(cases) != stats["changes"]:
        raise ValueError("Missing decisions")
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(review, cases))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    parser.add_argument("--path", type=Path, default=FOLDER / "match.pgn")
    args = parser.parse_args()
    print(json.dumps(audit(args.path, args.workers), indent=2))
