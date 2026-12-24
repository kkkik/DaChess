"""Replay the three matches, estimate performance and resample opening blocks."""

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import chess
import chess.pgn

from hisn import ROOT
from series import INC, LINES, RIVALS, SECONDS, start_board

# Single-thread references from CCRL Blitz, December 22, 2026. Ratings here
# are assumed anchors, never a claim that the short local clock is calibrated.
SOURCE = "https://computerchess.org.uk/404/rating_list_all.html"
ANCHORS = {"stockfish": 3793, "plentychess": 3773, "reckless": 3770}
HOME = "Hisn 7.1 Beatrice + Stockfish dev-20261223-2f24354c"
DIRECTORY = ROOT / "benchmarks" / "7.1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def expected(rating, anchors):
    return sum(1 / (1 + 10 ** ((e - rating) / 400)) for e in anchors) / len(anchors)


def estimate(fraction, anchors):
    if not 0 < fraction < 1:
        raise ValueError("A finite estimate requires a mixed score")
    low, high = min(anchors) - 10000, max(anchors) + 10000
    for _ in range(65):
        mid = (low + high) / 2
        if expected(mid, anchors) < fraction:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def audit(game, rival, index):
    h = game.headers
    hisn_white = index % 2 == 0
    title, line = LINES[index // 2]
    require(not game.errors and h["Round"] == str(index + 1), "Bad PGN or round order")
    require(
        h["White" if hisn_white else "Black"] == HOME
        and h["Black" if hisn_white else "White"] == RIVALS[rival],
        "Unexpected player",
    )
    required = {
        "TimeControl": f"{SECONDS}+{INC}",
        "Threads": "1",
        "HashMB": "96",
        "Ponder": "off",
        "Syzygy": "3-5",
        "OwnBook": "off",
        "Fusion": "off",
        "MoveOverheadMs": "25",
        "Opening": title,
    }
    require(all(h.get(k) == v for k, v in required.items()), "Unexpected controls")
    b = game.board()
    start = start_board(line)
    require(b.fen() == chess.STARTING_FEN, "Unexpected root")
    clocks = [SECONDS, SECONDS]
    for i, n in enumerate(game.mainline()):
        require(n.move in b.legal_moves, "Illegal move")
        if i < len(start.move_stack):
            require(
                n.move == start.move_stack[i] and n.emt() is None and n.clock() is None,
                "Bad opening",
            )
        else:
            require(
                n.emt() is not None and n.clock() is not None and min(n.emt(), n.clock()) >= 0,
                "Missing time",
            )
            require(abs(clocks[b.turn] - n.emt() + INC - n.clock()) <= 0.002, "Clock mismatch")
            clocks[b.turn] = n.clock()
            require(
                not any(
                    s in n.comment
                    for s in (
                        "Hisn opening book",
                        "Hisn lineage",
                        "Hisn fusion",
                        "switching to Solo",
                        "Search failed",
                    )
                ),
                "Unexpected fallback",
            )
        b.push(n.move)
    require(b.ply() > len(start.move_stack), "No game")
    if h["Termination"] == "time forfeit":
        require(not b.is_game_over(claim_draw=True), "Game over before forfeit")
        result = (
            "1/2-1/2" if b.has_insufficient_material(not b.turn) else "0-1" if b.turn else "1-0"
        )
    else:
        outcome = b.outcome(claim_draw=True)
        require(outcome and outcome.termination.name == h["Termination"], "Incorrect termination")
        result = outcome.result()
    require(result == h["Result"], "Wrong outcome")
    return 0.5 if result == "1/2-1/2" else float((result == "1-0") == hisn_white)


def read_games(path, rival):
    games = []
    with path.open(encoding="utf-8") as stream:
        while g := chess.pgn.read_game(stream):
            games.append(g)
    require(len(games) == len(LINES) * 2, "Incomplete series")
    return [(g, audit(g, rival, i)) for i, g in enumerate(games)]


def summarize(scores):
    return {
        "wins": scores.count(1),
        "draws": scores.count(0.5),
        "losses": scores.count(0),
        "points": sum(scores),
    }


def measure(folder=DIRECTORY):
    blocks = [0.0] * len(LINES)
    all_scores = []
    decisions = Counter()
    report = {}
    for rival in RIVALS:
        rows = read_games(folder / (rival + ".pgn"), rival)
        scores = [s for _, s in rows]
        for i, (game, s) in enumerate(rows):
            blocks[i // 2] += s
            if s == 1:
                decisions[game.headers["Termination"]] += 1
        all_scores.extend(scores)
        perf = estimate(sum(scores) / len(scores), [ANCHORS[rival]])
        report[rival] = dict(
            **summarize(scores),
            reference=ANCHORS[rival],
            relative_elo=round(perf - ANCHORS[rival], 1),
        )
    anchors = list(ANCHORS.values())
    rng = random.Random(710)
    # One resampling unit = all six games from an opening, including color reversals.
    sample = sorted(sum(rng.choices(blocks, k=len(blocks))) / len(all_scores) for _ in range(20000))
    interval = [round(estimate(sample[i], anchors)) for i in (500, 19499)]
    return {
        "series": report,
        "overall": summarize(all_scores),
        "white": summarize(all_scores[::2]),
        "black": summarize(all_scores[1::2]),
        "won_by": dict(decisions),
        "performance": round(estimate(sum(all_scores) / len(all_scores), anchors), 1),
        "opening_bootstrap_95": interval,
        "anchor_date": "2026-12-22",
        "anchor_source": SOURCE,
        "note": "Local estimate only. The interval covers opening resampling, not clock or calibration differences.",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", nargs="?", type=Path, default=DIRECTORY)
    print(json.dumps(measure(p.parse_args().folder), indent=2))
