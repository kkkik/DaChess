"""Verify all games and calculate the performance needed for a target Elo."""

import argparse
import json
from pathlib import Path

import chess.pgn

from hisn import ROOT
from performance import require
from rating import elo, sign_test
from trial82 import POSITIONS, start_board

FOLDER = ROOT / "benchmarks" / "8.2"


def required_fraction(goal, reference):
    return 1 / (1 + 10 ** ((reference - goal) / 400))


def evaluate(path, goal=4000, reference=3793):
    scores = []
    book = json.loads((ROOT / "branches.json").read_text())["entries"]
    hits = total = 0
    with path.open(encoding="utf-8") as f:
        for i in range(2 * len(POSITIONS)):
            game = chess.pgn.read_game(f)
            require(game and not game.errors, "Invalid game")
            title, line = POSITIONS[i // 2]
            home = i % 2 == 0
            h = game.headers
            expected = {
                "White" if home else "Black": "Hisn 8.2 Beatrice + Stockfish dev-20261223-2f24354c",
                "Black" if home else "White": "Stockfish 19",
                "Round": str(i + 1),
                "TimeControl": "4+0.06",
                "Opening": title,
                "OwnBook": "Hisn only",
                "Ponder": "off",
                "MoveOverheadMs": "25",
                "Syzygy": "3-5",
                "HashMB": "96",
                "Threads": "1",
                "Fusion": "offline opening preparation only",
            }
            require(all(h.get(k) == v for k, v in expected.items()), "Wrong controls")
            fixed = start_board(line).move_stack
            b = game.board()
            require(b.fen() == chess.STARTING_FEN, "Wrong starting position")
            clocks = [4.0, 4.0]
            for j, n in enumerate(game.mainline()):
                require(n.move in b.legal_moves, "Illegal move")
                if j < len(fixed):
                    require(
                        n.move == fixed[j] and n.emt() is None and n.clock() is None,
                        "Opening mismatch",
                    )
                else:
                    require(
                        n.emt() is not None
                        and n.clock() is not None
                        and min(n.emt(), n.clock()) >= 0,
                        "Missing clock",
                    )
                    require(
                        abs(clocks[b.turn] + 0.06 - n.emt() - n.clock()) <= 0.002, "Clock mismatch"
                    )
                    clocks[b.turn] = n.clock()
                    if "Hisn opening book" in n.comment:
                        require(b.turn == home, "Opponent book tag")
                        total += 1
                        if b.epd() in book:
                            require(n.move.uci() == book[b.epd()]["pv"][0], "Repertoire mismatch")
                            hits += 1
                b.push(n.move)
            if h["Termination"] == "time forfeit":
                require(not b.is_game_over(claim_draw=True), "Clock after game over")
                result = (
                    "1/2-1/2"
                    if b.has_insufficient_material(not b.turn)
                    else "0-1"
                    if b.turn
                    else "1-0"
                )
            else:
                outcome = b.outcome(claim_draw=True)
                require(outcome and outcome.termination.name == h["Termination"], "Bad termination")
                result = outcome.result()
            require(result == h["Result"], "Wrong score")
            scores.append(0.5 if result == "1/2-1/2" else float(home == (result == "1-0")))
        require(chess.pgn.read_game(f) is None, "Additional games")
    pairs = [sum(scores[j : j + 2]) for j in range(0, len(scores), 2)]
    delta = elo(sum(scores), len(scores))
    target = required_fraction(goal, reference)
    return {
        "wins": scores.count(1),
        "draws": scores.count(0.5),
        "losses": scores.count(0),
        "games": len(scores),
        "points": sum(scores),
        "book_moves": total,
        "new_book_moves": hits,
        "paired_sign_p": sign_test(pairs)[2],
        "reference": reference,
        "target": goal,
        "target_fraction": round(target, 5),
        "score_fraction": round(sum(scores) / len(scores), 5),
        "relative_elo": round(delta, 1) if delta is not None else None,
        "conditional_performance": round(reference + delta) if delta is not None else None,
        "note": "Uncalibrated local clock with Hisn opening preparation. Reference: CCRL Blitz, 22 Dec 2026. No official rating.",
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", nargs="?", default=FOLDER / "trial.pgn", type=Path)
    cli.add_argument("--goal", type=int, default=4000)
    args = cli.parse_args()
    print(json.dumps(evaluate(args.path, args.goal), indent=2))
