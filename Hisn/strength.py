"""Validate the 8.0.1 five-engine series and compute a conditional performance estimate."""

import argparse
import json
from pathlib import Path
from statistics import mean

import chess.pgn

from hisn import ROOT
from panel_match import TRIAL
from performance import require
from rating import elo, sign_test
from series import LINES, start_board

FOLDER = ROOT / "benchmarks" / "8.0.1"
ANCHOR = 3793
TEAM = "Hisn 8.0.1 Beatrice + Stockfish dev-20261223-2f24354c + PlentyChess 8.0.0 + Reckless 0.9.0 + Viridithas 20.0.0 + Stormphrax 8.0.0"


def evaluate(path, adaptive=False):
    full = 0
    team = TEAM.replace("8.0.1", "8.1") if adaptive else TEAM
    scores = []
    times = [[], []]
    reviewed = changed = votes = 0
    with path.open(encoding="utf-8") as f:
        for i in range(2 * len(TRIAL)):
            game = chess.pgn.read_game(f)
            require(game and not game.errors, "Missing game or invalid PGN")
            home = i % 2 == 0
            title, san = LINES[TRIAL[i // 2]]
            expected = {
                "Round": str(i + 1),
                "White" if home else "Black": team,
                "Black" if home else "White": "Stockfish 19",
                "Opening": title,
                "Threads": "5",
                "HashMB": "96",
                "MoveTimeMs": "280",
                "Ponder": "off",
                "Fusion": "adaptive" if adaptive else "on",
                "OwnBook": "off",
                "Syzygy": "3-5",
            }
            require(
                all(game.headers.get(k) == v for k, v in expected.items()), "Incorrect controls"
            )
            fixed = start_board(san).move_stack
            b = chess.Board()
            old = full if adaptive else votes
            for j, node in enumerate(game.mainline()):
                require(node.move in b.legal_moves, "Invalid move")
                if j < len(fixed):
                    require(node.move == fixed[j] and node.emt() is None, "Wrong opening")
                else:
                    require(node.emt() is not None and node.emt() >= 0, "Missing time")
                    times[int(b.turn != home)].append(node.emt())
                    require(
                        not any(
                            key in node.comment
                            for key in (
                                "lineage",
                                "opening book",
                                "unavailable",
                                "switching",
                                "failed",
                            )
                        ),
                        "Wrong mode",
                    )
                    if "Hisn full threads" in node.comment:
                        require(
                            adaptive
                            and b.turn == home
                            and node.comment.endswith("Hisn full threads 5"),
                            "Unexpected single search",
                        )
                        full += 1
                    if "Hisn fusion " in node.comment:
                        require(not adaptive, "Unexpected panel")
                        require(b.turn == home, "Invalid player")
                        a, x, y, z, w, mode, m = node.comment.split("Hisn fusion ")[1].split()
                        helpers = [x, y, z, w]
                        votes += 1
                        require(
                            m == node.move.uci()
                            and all(b.parse_uci(p) in b.legal_moves for p in [a, *helpers]),
                            "Invalid vote",
                        )
                        if mode == "verified":
                            reviewed += 1
                            alt = max(helpers, key=helpers.count)
                            require(
                                helpers.count(alt) >= 3 and a != alt and m in (a, alt),
                                "Bad challenge",
                            )
                            changed += int(m != a)
                        else:
                            require(
                                a == m and mode == ("agreement" if a in helpers else "anchor"),
                                "Bad choice",
                            )
                b.push(node.move)
            result = b.outcome(claim_draw=True)
            require(
                (full if adaptive else votes) > old
                and result
                and game.headers["Result"] == result.result()
                and game.headers["Termination"] == result.termination.name,
                "Incomplete result",
            )
            scores.append(0.5 if result.winner is None else float(result.winner == home))
        require(chess.pgn.read_game(f) is None, "Unexpected extra game")
    delta = elo(sum(scores), len(scores))
    up, down, p = sign_test([sum(scores[i : i + 2]) for i in range(0, len(scores), 2)])
    return {
        "games": len(scores),
        "wins": scores.count(1),
        "draws": scores.count(0.5),
        "losses": scores.count(0),
        "points": sum(scores),
        "pairs_won": up,
        "pairs_lost": down,
        "sign_test_p": p,
        **({"full_search_moves": full} if adaptive else {"five_way_moves": votes}),
        "reviews": reviewed,
        "changes": changed,
        "mean_elapsed_ms": {
            "Beatrice": round(mean(times[0]) * 1000, 1),
            "Stockfish": round(mean(times[1]) * 1000, 1),
        },
        "relative_elo": round(delta, 1) if delta is not None else None,
        "reference": ANCHOR,
        "conditional_elo": round(ANCHOR + delta) if delta is not None else None,
        "caveat": "CCRL Blitz 2026-12-22 single-thread anchor. Different hardware, threads and time control. Small local sample only.",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", nargs="?", type=Path, default=FOLDER / "match.pgn")
    cli.add_argument("--adaptive", action="store_true")
    args = cli.parse_args()
    print(json.dumps(evaluate(args.path, args.adaptive), indent=2))
