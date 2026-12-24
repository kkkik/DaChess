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
from series import LINES, RIVALS, settings, start_board

OPENING = "e4 e6 d4 d5 e5 c5 c3 Nc6 Nf3 Qb6 a3 Nh6 Bd3 cxd4 O-O Bd7 b4 Rc8"
MS = 350


# Predefined test positions played from both sides.
TRIAL = (1, 2, 3, 4, 5, 7, 12, 13)


def trial(index):
    return play("stockfish", index)


def adaptive_trial(index):
    return play("stockfish", index, True)


def play(rival, index=None, adaptive=False):
    extended = index is not None
    title, line = LINES[TRIAL[index]] if extended else ("French Advance", OPENING)
    threads, ms = (5, 280) if extended else (3, MS)
    first_round = 2 * (index if extended else list(RIVALS).index(rival)) + 1
    games = []
    opts = settings(rival, title)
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
        home.configure({"OwnBook": not extended, "Fusion": True})
        home.configure({"FusionMinMs": 1000 if adaptive else 250})
        for e in (home, away):
            e.configure(
                {
                    "Threads": threads,
                    "Hash": 96,
                    "SyzygyPath": str(tables.DIRECTORY),
                    ("Move Overhead" if "Move Overhead" in e.options else "MoveOverhead"): 25,
                }
            )
            e.ping()
        for i, color in enumerate((chess.WHITE, chess.BLACK)):
            players = {color: home, not color: away}
            b = start_board(line)
            g = chess.pgn.Game.from_board(b)
            g.headers.update(
                Event="Hisn " + VERSION + " live panel demonstration",
                Site="Local",
                Date=datetime.date.today().strftime("%Y.%m.%d"),
                Round=str(first_round + i),
                White=players[True].id["name"],
                Black=players[False].id["name"],
                MoveTimeMs=str(ms),
                Threads=str(threads),
                HashMB="96",
                Fusion="adaptive" if adaptive else "on",
                OwnBook="off" if extended else "Hisn only",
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
                    b, chess.engine.Limit(time=ms / 1000), game=g, info=chess.engine.INFO_BASIC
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
            if adaptive and not any("Hisn full threads 5" in n.comment for n in g.mainline()):
                raise ValueError("Expected full search")
            if (
                extended
                and not adaptive
                and not any(
                    "Hisn fusion " in n.comment
                    and len(n.comment.split("Hisn fusion ")[1].split()) == 7
                    for n in g.mainline()
                )
            ):
                raise ValueError("Five active engines required")
            games.append(str(g))
    return games


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=Path("panel.pgn"))
    cli.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    cli.add_argument("--five-engines", action="store_true")
    cli.add_argument("--adaptive", action="store_true")
    args = cli.parse_args()
    with args.out.open("x", encoding="utf-8") as f, ThreadPoolExecutor(args.workers) as pool:
        groups = (
            pool.map(adaptive_trial if args.adaptive else trial, range(len(TRIAL)))
            if args.five_engines or args.adaptive
            else pool.map(play, RIVALS)
        )
        for j, group in enumerate(groups):
            if j:
                f.write("\n")
            f.write("\n\n".join(group) + "\n")
            f.flush()
