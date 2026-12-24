import csv
import json
import os
import unittest
from unittest.mock import patch

import chess.engine
import chess.syzygy

import board
import fusion
import hisn
import six_tables
import strength
import tables
from endgame_test import outcome

DATA = hisn.ROOT / "benchmarks" / "8.1"


class AdaptiveTests(unittest.TestCase):
    def test_threshold(self):
        for ms, cutoff, want in (
            (280, 1000, False),
            (280, 250, True),
            (999, 1000, False),
            (1000, 1000, True),
        ):
            self.assertEqual(
                fusion.eligible(chess.engine.Limit(time=ms / 1000), None, 25, cutoff), want
            )
        self.assertFalse(
            fusion.eligible(chess.engine.Limit(white_clock=10, black_clock=10), None, 25, 250)
        )

    def test_short_ui(self):
        e = hisn.Hisn(solo=True)
        self.addCleanup(e.close)
        g = board.state(e, {"moves": ["f2f3", "e7e5", "g2g4"], "think": True, "seconds": 0.28})
        self.assertEqual(g["san"][-1], "Qh4#")

    def test_route_changes(self):
        with patch.dict(os.environ, {"HISN_TABLE_LIMIT": "5"}):
            e = hisn.Hisn(threads=5, memory=96)
        self.addCleanup(e.close)
        if not e.panel.ready:
            self.skipTest("Requires helper engines")
        e.use_book = False
        for ms, team in [(1000, True), (280, False)]:
            messages = []
            b = chess.Board()
            m = e.choose(b, chess.engine.Limit(time=ms / 1000), None, messages.append)
            self.assertEqual(e.panel.concurrent, team)
            self.assertIn(m, b.legal_moves)
            prefix = "info string Hisn fusion" if team else "info string Hisn full threads 5"
            self.assertTrue(any(line.startswith(prefix) for line in messages))

    def test_six_rook_cases(self):
        with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
            if six_tables.attach(tb) < 10:
                self.skipTest("Install all ten six-piece classes")
            with (DATA / "rooks.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 150)
            self.assertEqual(len({r["fen"] for r in rows}), 150)
            for r in rows:
                b = chess.Board(r["fen"])
                self.assertTrue(b.is_valid())
                self.assertEqual(outcome(tb, b), int(r["wdl"]))
                for label in ("five", "six"):
                    b.push_uci(r[label])
                    self.assertEqual(-outcome(tb, b), int(r[label + "_wdl"]))
                    b.pop()
                self.assertEqual(r["wdl"], r["six_wdl"])

    def test_event(self):
        self.assertEqual(
            json.loads((DATA / "report.json").read_text()),
            strength.evaluate(DATA / "match.pgn", True),
        )

    def test_winning_replay(self):
        import chess.pgn

        replay = board.highlights("Beatrice-8.1.pgn")[0]
        with (DATA / "match.pgn").open() as f:
            for _ in range(15):
                game = chess.pgn.read_game(f)
        self.assertEqual(replay, [m.uci() for m in game.mainline_moves()])
        self.assertEqual(game.headers["Result"], "1-0")
        self.assertTrue(game.end().board().is_checkmate())
