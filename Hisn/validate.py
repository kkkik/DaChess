"""Replay the published matches and audit WDL labels plus winning DTZ choices."""

import csv
from collections import Counter

import chess
import chess.pgn
import chess.syzygy

import tables
from audit_five import verify
from clock_match import FRESH
from endgame_test import outcome
from hisn import ROOT
from parallel_suite import SUITE


def audit(tb):
    count = wins = 0
    results, conversions = Counter(), Counter()
    with (ROOT / "benchmarks/endgames.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            board = chess.Board(row["fen"])
            value = outcome(tb, board)
            assert value == int(row["wdl"])
            count += 1
            wins += value == 2
            distances = {}
            for move in list(board.legal_moves):
                zero = board.is_zeroing(move)
                board.push(move)
                if outcome(tb, board) == -2:
                    distances[move] = (
                        1 if zero or board.is_checkmate() else 1 + abs(tb.probe_dtz(board))
                    )
                board.pop()
            for player in ["hisn2", "hisn1", "sf", "sf_tables"]:
                move = board.parse_uci(row[player])
                board.push(move)
                played = -outcome(tb, board)
                board.pop()
                assert int(row[player + "_wdl"]) == played
                results[player] += value == played
                if value == 2:
                    conversions[player] += distances.get(move) == min(distances.values())
    print("Preserved outcome", count, dict(results))
    print("Minimum winning distance to zeroing or mate", wins, dict(conversions))


def replay():
    for path in sorted((ROOT / "benchmarks").glob("*.pgn")):
        batch = path.name in ("v5-control.pgn", "v6-trial.pgn")
        checked = batch or path.name == "v5-fresh.pgn"
        results = Counter()
        votes = Counter()
        openings = []
        with path.open(encoding="utf-8") as stream:
            while game := chess.pgn.read_game(stream):
                assert not game.errors
                home = ("Hisn 2.0", "Hisn 3.0", "Hisn 4.0", "Hisn 5.0", "Hisn 6.0")
                is_white = game.headers["White"].startswith(home)
                assert game.headers["White" if is_white else "Black"].startswith(home)
                assert is_white == (int(game.headers["Round"]) % 2 == 1)
                board = game.board()
                if checked:
                    assert int(game.headers["Round"]) == len(openings) + 1
                    assert game.headers["Black" if is_white else "White"] == "Stockfish 19"
                    assert game.headers["TimeControl"] == "4+0.06"
                    assert game.headers["Syzygy"] == "3-5"
                    assert game.headers["Threads"] == "2"
                    assert game.headers["HashMB"] == "96"
                    assert (
                        game.headers["White" if is_white else "Black"]
                        == f"Hisn {path.name[1]}.0 + Stockfish dev-20261223-2f24354c"
                    )
                    clocks = [4.0, 4.0]
                opening = []
                for node in game.mainline():
                    assert node.move in board.legal_moves
                    if node.emt() is None:
                        opening.append(node.move.uci())
                    elif path.name.startswith(("fusion", "v4", "v5", "v6")):
                        assert node.clock() is not None and node.clock() >= 0
                    if checked and node.emt() is not None:
                        t = board.turn
                        assert abs(clocks[t] + 0.06 - node.emt() - node.clock()) < 0.002
                        clocks[t] = node.clock()
                        if "Hisn only legal reply" in node.comment:
                            assert t == is_white and board.legal_moves.count() == 1
                    if "Hisn fusion" in node.comment:
                        assert board.turn == is_white
                        tokens = node.comment.split("Hisn fusion ")[-1].split()
                        assert len(tokens) == 5
                        a, p, r, mode, chosen = tokens
                        for move in [a, p, r, chosen]:
                            assert board.parse_uci(move) in board.legal_moves
                        assert chosen == node.move.uci()
                        assert mode in ("agreement", "anchor", "verified")
                        if mode == "verified":
                            assert p == r and p != a and chosen in [a, p]
                        else:
                            assert a == chosen
                        votes[mode] += 1
                        votes["changed"] += chosen != a
                    board.push(node.move)
                openings.append(opening)
                if len(openings) % 2 == 0:
                    assert openings[-1] == openings[-2]
                if game.headers.get("Termination") == "time forfeit":
                    assert not board.is_game_over(claim_draw=True)
                    assert game.headers["Result"] in ("1-0", "0-1", "1/2-1/2")
                else:
                    assert board.result(claim_draw=True) == game.headers["Result"]
                result = game.headers["Result"]
                key = (
                    "unfinished"
                    if result == "*"
                    else "draw"
                    if result == "1/2-1/2"
                    else "win"
                    if (result == "1-0") == is_white
                    else "loss"
                )
                results[key] += 1
                if key == "win":
                    print(
                        path.name, game.headers["Round"], game.headers["Termination"], board.ply()
                    )
        assert openings and len(openings) % 2 == 0
        if checked:
            lines = SUITE if batch else FRESH
            assert len(openings) == 2 * len(lines)
            for line, moves in zip(lines, openings[::2], strict=True):
                b = chess.Board()
                assert [b.push_san(san).uci() for san in line.split()] == moves
        print(path.name, dict(results), dict(votes))


if __name__ == "__main__":
    from performance import measure

    replay()
    print("Beatrice 7.1", measure())
    with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
        audit(tb)
        if tables.coverage(tb) == 5:
            for suffix in ("", "-500"):
                verify(ROOT / "benchmarks" / f"five{suffix}.csv")
                verify(ROOT / "benchmarks" / f"five-prior{suffix}.csv", ["hisn4"])
