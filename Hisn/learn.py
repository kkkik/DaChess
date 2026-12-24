"""Review lost PGN games offline. Verify alternatives before saving fast-play replies."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from hisn import executable

SCAN = 60000
VERIFY = 2500000


def review(task):
    game, color = task
    board = game.board()
    positions = []
    with chess.engine.SimpleEngine.popen_uci(executable()) as sf:
        sf.configure({"Threads": 1, "Hash": 64})
        for ply, node in enumerate(game.mainline()):
            move = node.move
            if (
                "MoveTimeMs" in game.headers
                and node.emt() is None
                and game.headers.get("Event", "").endswith("live panel demonstration")
            ):
                board.push(move)
                continue
            if board.turn == color and ply >= 8 and board.occupied.bit_count() > 4:
                info = sf.analyse(board, chess.engine.Limit(nodes=SCAN))
                score = info["score"].pov(color).score(mate_score=10000)
                if info["pv"][0] != move and -200 <= score <= 400:
                    old = sf.analyse(board, chess.engine.Limit(nodes=SCAN), root_moves=[move])
                    previous = old["score"].pov(color).score(mate_score=10000)
                    if score - previous >= 15:
                        positions.append((score - previous, board.copy(), move))
            board.push(move)
        records = {}
        for _, b, played in sorted(positions, key=lambda row: row[0], reverse=True)[:5]:
            fresh = sf.analyse(b, chess.engine.Limit(nodes=VERIFY), game=object())
            chosen = fresh["pv"][0]
            if chosen == played or fresh["depth"] < 16:
                continue
            # Reset search state. Require a second search with both moves
            # given equal consideration and a meaningful score difference.
            pair = sf.analyse(
                b,
                chess.engine.Limit(nodes=VERIFY),
                root_moves=[chosen, played],
                multipv=2,
                game=object(),
            )
            scores = [p["score"].pov(color).score(mate_score=10000) for p in pair]
            if (
                pair[0]["pv"][0] != chosen
                or scores[0] - scores[1] < 20
                or any(p.get("lowerbound") or p.get("upperbound") for p in pair)
            ):
                continue
            records[b.epd()] = {
                "pv": [m.uci() for m in fresh["pv"][:4]],
                "nodes": fresh["nodes"],
                "depth": fresh["depth"],
                "cp": scores[0],
                "played": played.uci(),
                "previous_cp": scores[1],
                "round": game.headers.get("Round", "?"),
                "opponent": game.headers["Black" if color else "White"],
            }
            print(b.fullmove_number, played, chosen, scores, flush=True)
        return records


def learn(args):
    tasks = []
    for file in args.games:
        with Path(file).open(encoding="utf-8") as stream:
            while game := chess.pgn.read_game(stream):
                if game.errors:
                    raise ValueError(f"Invalid game in {file}")
                for side, player, loss in [(True, "White", "0-1"), (False, "Black", "1-0")]:
                    if (
                        game.headers[player].startswith(args.player)
                        and game.headers["Result"] == loss
                    ):
                        tasks.append((game, side))
    entries = {}
    with ThreadPoolExecutor(args.workers) as pool:
        for records in pool.map(review, tasks):
            entries.update(records)
    with Path(args.out).open("x", encoding="utf-8") as f:
        json.dump({"entries": entries}, f, sort_keys=True, indent=2)
        f.write("\n")
    print(len(tasks), "losses reviewed;", len(entries), "replies confirmed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", nargs="+")
    parser.add_argument("--player", default="Hisn 8.0.1")
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--out", default="review.json")
    learn(parser.parse_args())
