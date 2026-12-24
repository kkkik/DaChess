"""Exercise history, live fusion and tactical shortcuts in six fixed-time games."""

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

import tables
from hisn import ROOT, VERSION
from series import RIVALS, settings, start_board

OPENING = "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 a3 Nh6 Bd3 cxd4 O-O Bd7 b4 Rc8"
MS = 350


def play(rival):
    games = []
    opts = settings(rival, "French Advance")
    env = {**os.environ, "HISN_CLOCK_ONLY": "0", "HISN_TABLE_LIMIT": "5"}
    with ExitStack() as stack:
        home = stack.enter_context(
            chess.engine.SimpleEngine.popen_uci([sys.executable, str(ROOT / "hisn.py")], env=env)
        )
        away = stack.enter_context(chess.engine.SimpleEngine.popen_uci(opts.opponent))
        if (
            not home.id["name"].startswith("Hisn " + VERSION)
            or not all(
                x in home.id["name"]
                for x in ["Stockfish dev-20261223-2f24354c", "PlentyChess 8.0.0", "Reckless 0.9.0"]
            )
            or away.id["name"] != RIVALS[rival]
        ):
            raise RuntimeError((home.id, away.id))
        home.configure({"OwnBook": True, "Fusion": True})
        for e in (home, away):
            e.configure(
                {
                    "Threads": 3,
                    "Hash": 96,
                    "SyzygyPath": str(tables.DIRECTORY),
                    ("Move Overhead" if "Move Overhead" in e.options else "MoveOverhead"): 25,
                }
            )
            e.ping()
        for i, color in enumerate((chess.WHITE, chess.BLACK)):
            players = {color: home, not color: away}
            b = start_board(OPENING)
            g = chess.pgn.Game.from_board(b)
            g.headers.update(
                Event="Beatrice 7.1 live panel demonstration",
                Site="Local",
                Date=datetime.date.today().strftime("%Y.%m.%d"),
                Round=str(1 + i + 2 * list(RIVALS).index(rival)),
                White=players[True].id["name"],
                Black=players[False].id["name"],
                MoveTimeMs=str(MS),
                Threads="3",
                HashMB="96",
                Fusion="on",
                OwnBook="Hisn only",
                Syzygy="3-5",
                Ponder="off",
                Opening=opts.title,
            )
            node = g.end()
            node.comment = "End of fixed opening"
            while not b.is_game_over(claim_draw=True) and b.ply() < 500:
                turn = b.turn
                t = perf_counter()
                ans = players[turn].play(
                    b, chess.engine.Limit(time=MS / 1000), game=g, info=chess.engine.INFO_BASIC
                )
                elapsed = perf_counter() - t
                if ans.move not in b.legal_moves:
                    raise ValueError(ans)
                node = node.add_variation(ans.move)
                b.push(ans.move)
                node.set_emt(elapsed)
                msg = ans.info.get("string", "")
                if any(s in msg for s in ["unavailable", "switching to Solo", "Search failed"]):
                    raise RuntimeError(msg)
                if turn == color and msg.startswith("Hisn "):
                    node.comment += " " + msg
            outcome = b.outcome(claim_draw=True)
            g.headers["Result"] = b.result(claim_draw=True)
            g.headers["Termination"] = outcome.termination.name if outcome else "Ply cap"
            print(rival, i + 1, b.ply(), g.headers["Result"], flush=True)
            games.append(str(g))
    return games


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("panel.pgn"))
    cli.add_argument("--workers", type=int, choices=range(1, 4), default=3)
    args = cli.parse_args()
    with args.out.open("x", encoding="utf-8") as f, ThreadPoolExecutor(args.workers) as pool:
        games = [record for group in pool.map(play, RIVALS) for record in group]
        f.write("\n\n".join(games) + "\n")
