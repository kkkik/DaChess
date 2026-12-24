"""Paired games from short openings. Enforce a shared game clock plus increment."""

import argparse
import datetime
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from pathlib import Path
from time import perf_counter

import chess.engine
import chess.pgn
import chess.syzygy

import tables
from hisn import ROOT, VERSION, executable

OPENINGS = [
    "e4 e5 f4 exf4 Nf3 g5 h4 g4 Ne5",
    "d4 Nf6 c4 c5 d5 e6 Nc3 exd5 cxd5 d6",
    "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6",
    "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7",
    "d4 Nf6 c4 c5 d5 b5 cxb5 a6 bxa6 Bxa6",
    "e4 e6 d4 d5 Nc3 Bb4 e5 c5 a3 Bxc3+ bxc3 Ne7",
]


# Play both sides of every line. The empty sequence starts from move one.
EXTRA = [
    "",
    "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5",
    "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5",
    "e4 c5 d4 cxd4 c3 dxc3 Nxc3",
    "d4 f5 g3 Nf6 Bg2 g6",
    "e4 e5 f4 exf4 Bc4 Nf6 Nc3",
]


# A third set of sharp gambits and countergambits. Keep the same line
# for both colors and retain all results including the return game.
GAMBITS = [
    "d4 d5 c4 e5 dxe5 d4 Nf3 Nc6",
    "e4 d5 exd5 Nf6 d4 Bg4",
    "e4 e5 Nf3 Nc6 d4 exd4 c3 dxc3 Nxc3",
    "e4 e5 Nf3 f5 Nxe5 Qf6",
    "d4 f5 e4 fxe4 Nc3 Nf6 Bg5",
    "e4 e5 Nf3 Nc6 Bb5 f5",
]


# A separate suite. None of these lines feed the book builders.
FRESH = [
    "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6 Bg5 e6 f4 Qb6",
    "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 O-O c3 d5",
    "d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5 e4 Nxc3 bxc3 Bg7",
    "d4 d5 c4 c6 Nc3 Nf6 Nf3 e6 Bg5 dxc4 e4 b5",
    "e4 e6 d4 d5 Nd2 c5 exd5 Qxd5 Ngf3 cxd4 Bc4 Qd6",
    "d4 Nf6 c4 e6 Nf3 d5 g3 Bb4+ Bd2 Be7 Bg2 O-O O-O dxc4",
    "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6 h4 h6",
    "e4 e5 Nf3 Nc6 Bc4 Nf6 d4 exd4 O-O Nxe4 Re1 d5",
    "c4 e5 Nc3 Nc6 g3 g6 Bg2 Bg7 e3 d6 Nge2 f5",
    "e4 c5 Nf3 Nc6 d4 cxd4 Nxd4 Nf6 Nc3 e5 Ndb5 d6 Bg5 a6",
    "d4 Nf6 c4 e6 Nc3 Bb4 Qc2 d5 cxd5 exd5 Bg5 c5",
    "e4 d6 d4 Nf6 Nc3 g6 f4 Bg7 Nf3 O-O Bd3 Na6",
]


def pair(args, opening, index):
    version = getattr(args, "version", VERSION)
    script = getattr(args, "script", ROOT / "hisn.py")
    with ExitStack() as stack:
        home = stack.enter_context(
            chess.engine.SimpleEngine.popen_uci(
                [sys.executable, str(script)],
                env={**os.environ, "HISN_CLOCK_ONLY": "1", "HISN_TABLE_LIMIT": "5"},
            )
        )
        away = stack.enter_context(
            chess.engine.SimpleEngine.popen_uci(getattr(args, "opponent", None) or executable())
        )
        if not home.id["name"].startswith(f"Hisn {version} + Stockfish dev-20261223-2f24354c"):
            raise RuntimeError(home.id)
        if away.id["name"] != getattr(args, "expected", "Stockfish 19"):
            raise RuntimeError(away.id)
        if "Fusion" in home.options:
            home.configure({"Fusion": False})
        book = getattr(args, "book", True)
        if not book:
            home.configure({"OwnBook": False})
        for engine in (home, away):
            engine.configure(
                {
                    "Hash": 96,
                    "Threads": args.threads,
                    ("Move Overhead" if "Move Overhead" in engine.options else "MoveOverhead"): 25,
                    "SyzygyPath": str(tables.DIRECTORY),
                }
            )
            engine.ping()
        records = []
        for side in (True, False):
            board = chess.Board()
            game = chess.pgn.Game()
            players = {side: home, not side: away}
            names = {side: home.id["name"].split(" + PlentyChess")[0], not side: away.id["name"]}
            remaining = {True: args.seconds, False: args.seconds}
            game.headers.update(
                Event=f"Hisn {version} clock test",
                Date=datetime.date.today().strftime("%Y.%m.%d"),
                Fusion="offline opening preparation only" if book else "off",
                Site="Local",
                Round=str(2 * index + 2 - int(side)),
                White=names[True],
                Black=names[False],
                TimeControl=f"{args.seconds}+{args.inc}",
                HashMB="96",
                Threads=str(args.threads),
                Syzygy=f"3-{args.coverage}",
                OwnBook="Hisn only" if book else "off",
            )
            if hasattr(args, "title"):
                game.headers["Opening"] = args.title
                game.headers["Ponder"] = "off"
                game.headers["MoveOverheadMs"] = "25"
                game.headers["Event"] = "Hisn Beatrice 7.1 | Engine series"
            node = game
            for san in opening.split():
                node = node.add_variation(board.push_san(san))
            if opening:
                node.comment = "End of fixed opening"
            while not board.is_game_over(claim_draw=True) and board.ply() < 500:
                turn = board.turn
                limit = chess.engine.Limit(
                    white_clock=remaining[True],
                    black_clock=remaining[False],
                    white_inc=args.inc,
                    black_inc=args.inc,
                )
                start = perf_counter()
                answer = players[turn].play(board, limit, game=game, info=chess.engine.INFO_BASIC)
                elapsed = perf_counter() - start
                remaining[turn] -= elapsed
                if remaining[turn] < 0:
                    game.headers["Result"] = (
                        "1/2-1/2"
                        if board.has_insufficient_material(not turn)
                        else "0-1"
                        if turn
                        else "1-0"
                    )
                    game.headers["Termination"] = "time forfeit"
                    break
                if answer.move not in board.legal_moves:
                    raise RuntimeError(answer)
                remaining[turn] += args.inc
                node = node.add_variation(answer.move)
                board.push(answer.move)
                node.set_emt(elapsed)
                node.set_clock(remaining[turn])
                label = answer.info.get("string", "")
                if label.startswith("Hisn "):
                    node.comment += " " + label
                if "Search failed" in label or "switching to Solo" in label:
                    raise RuntimeError(label)
            else:
                outcome = board.outcome(claim_draw=True)
                game.headers["Result"] = board.result(claim_draw=True)
                game.headers["Termination"] = outcome.termination.name if outcome else "Ply cap"
            records.append(str(game))
            print(
                away.id["name"],
                game.headers["Round"],
                game.headers["Result"],
                game.headers["Termination"],
                board.ply(),
                flush=True,
            )
        return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seconds", type=int, default=6)
    p.add_argument("--inc", type=float, default=0.08)
    p.add_argument("--workers", type=int, choices=range(1, 5), default=1)
    p.add_argument("--out", default="clock.pgn")
    p.add_argument("--fresh", action="store_true", help="Twelve additional paired openings")
    p.add_argument("--extra", action="store_true", help="Second set of paired openings")
    p.add_argument("--gambits", action="store_true")
    p.add_argument("--threads", type=int, choices=range(1, 17), default=3)
    args = p.parse_args()
    lines = FRESH if args.fresh else GAMBITS if args.gambits else EXTRA if args.extra else OPENINGS
    if not tables.available() or args.seconds < 1 or args.inc < 0:
        p.error("Install tables and supply valid time controls")
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
        args.coverage = tables.coverage(tb)
    with (
        Path(args.out).open("x", encoding="utf-8") as out,
        ThreadPoolExecutor(args.workers) as pool,
    ):
        pairs = [pool.submit(pair, args, move, i) for i, move in enumerate(lines)]
        for task in pairs:
            for record in task.result():
                print(record, end="\n\n", file=out, flush=True)
