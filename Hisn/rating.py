"""Descriptive score and relative Elo for completed, color-reversed games."""

import argparse
import math
from pathlib import Path

import chess.pgn


def elo(points, games):
    if not 0 <= points <= games or not games:
        raise ValueError("Invalid score")
    if points in (0, games):
        return None
    return 400 * math.log10(points / (games - points))


def sign_test(pair_points):
    # Discard tied pairs. Compute the exact two-sided sign test on the rest.
    up = sum(p > 1 for p in pair_points)
    down = sum(p < 1 for p in pair_points)
    n = up + down
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(up, down) + 1)) / (2**n))
    return up, down, p


def report(path):
    pairs = []
    scores = []
    with path.open(encoding="utf-8") as f:
        while game := chess.pgn.read_game(f):
            headers = game.headers
            white = len(scores) % 2 == 0
            us = headers["White" if white else "Black"]
            them = headers["Black" if white else "White"]
            controls = tuple(headers[k] for k in ("TimeControl", "HashMB", "Threads", "Syzygy"))
            if game.errors or not us.startswith("Hisn ") or them != "Stockfish 19":
                raise ValueError("Expected Hisn vs Stockfish 19 in reversed pairs")
            if not scores:
                group = (us, them, controls)
            if (us, them, controls) != group:
                raise ValueError("Mixed engines or settings")
            fixed = tuple(n.move for n in game.mainline() if n.emt() is None)
            result = headers["Result"]
            if result not in ("1-0", "0-1", "1/2-1/2"):
                raise ValueError("Incomplete game")
            scores.append(0.5 if result == "1/2-1/2" else int(white == (result == "1-0")))
            if white:
                opening = fixed
            elif opening != fixed:
                raise ValueError("Opening mismatch")
            else:
                pairs.append(sum(scores[-2:]))
    if not pairs or len(scores) != 2 * len(pairs):
        raise ValueError("Missing paired game")
    wins, losses, p = sign_test(pairs)
    delta = elo(sum(scores), len(scores))
    print(path.name, "W/D/L", scores.count(1), scores.count(0.5), scores.count(0))
    print(f"Score {sum(scores)}/{len(scores)}. Pairs won/lost {wins}/{losses}. Sign test p={p:.4f}")
    print(
        "Sample Elo difference vs Stockfish 19",
        round(delta, 1) if delta is not None else "unbounded",
    )
    print("This is a score conversion within the sample. No absolute rating is assigned.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pgn", type=Path, nargs="+")
    for path in parser.parse_args().pgn:
        report(path)
