"""Play paired standard-chess openings, with alternating colors and no adjudication."""

import argparse
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter

import chess.engine
import chess.pgn

import tables
from hisn import ROOT, executable

OPENINGS = [
    "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6",
    "d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O Bd3 d5",
    "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7",
    "d4 d5 c4 c6 Nf3 Nf6 Nc3 e6 e3 Nbd7",
]


def match(args):
    results = Counter()
    with ExitStack() as stack:
        hisn = stack.enter_context(
            chess.engine.SimpleEngine.popen_uci([sys.executable, str(ROOT / "hisn.py")])
        )
        opponent = [sys.executable, args.opponent] if args.opponent else executable()
        sf = stack.enter_context(chess.engine.SimpleEngine.popen_uci(opponent))
        if "Stockfish" not in hisn.id["name"] or "Stockfish" not in sf.id["name"]:
            raise RuntimeError("Hisn is not using the reference engine")
        hisn.configure({"OwnBook": False})
        for engine in [hisn, sf]:
            engine.configure({"Threads": 1, "Hash": 64, "Move Overhead": 25})
            if tables.available():
                engine.configure({"SyzygyPath": str(tables.DIRECTORY)})
            engine.ping()
        out = stack.enter_context(Path(args.out).open("x", encoding="utf-8"))
        for i, opening in enumerate(OPENINGS[: args.pairs]):
            for color in [chess.WHITE, chess.BLACK]:
                players = {color: hisn, not color: sf}
                board = chess.Board()
                game = chess.pgn.Game()
                game.headers.update(
                    Event="Hisn paired test",
                    Site="Local",
                    Round=str(2 * i + 2 - int(color)),
                    White=players[True].id["name"],
                    Black=players[False].id["name"],
                    TimeControl="?",
                    MoveTimeMs=str(args.ms),
                    Threads="1",
                    HashMB="64",
                    Syzygy="3-4" if tables.available() else "none",
                )
                node = game
                for san in opening.split():
                    node = node.add_variation(board.push_san(san))
                node.comment = "End of fixed opening"
                while not board.is_game_over(claim_draw=True) and board.ply() < 500:
                    player = players[board.turn]
                    t = perf_counter()
                    answer = player.play(board, chess.engine.Limit(time=args.ms / 1000), game=game)
                    elapsed = perf_counter() - t
                    if answer.move not in board.legal_moves:
                        raise RuntimeError(f"Illegal move from {player.id} at {board.fen()}")
                    node = node.add_variation(answer.move)
                    node.set_emt(elapsed)
                    board.push(answer.move)
                outcome = board.outcome(claim_draw=True)
                game.headers["Result"] = board.result(claim_draw=True)
                game.headers["Termination"] = outcome.termination.name if outcome else "Ply cap"
                key = (
                    "unfinished"
                    if not outcome
                    else "draw"
                    if outcome.winner is None
                    else "win"
                    if outcome.winner == color
                    else "loss"
                )
                results[key] += 1
                print(game, file=out, end="\n\n", flush=True)
                print(game.headers["Round"], key, board.ply(), dict(results), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ms", type=int, default=100)
    parser.add_argument("--pairs", type=int, choices=range(1, 5), default=4)
    parser.add_argument("--out", default="match.pgn")
    parser.add_argument("--opponent", help="Path to the previous hisn.py instead of bare Stockfish")
    args = parser.parse_args()
    if args.ms <= 0:
        parser.error("Use positive milliseconds")
    match(args)
