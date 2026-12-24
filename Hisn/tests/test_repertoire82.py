import json
import unittest

import chess.engine

import goal
import repertoire
from hisn import ROOT


class OpeningTests(unittest.TestCase):
    def test_new_records(self):
        new = json.loads((ROOT / "branches.json").read_text())["entries"]
        self.assertEqual(len(new), 88)
        self.assertEqual(len(repertoire.entries()), 476)
        for position, entry in new.items():
            b = chess.Board(position)
            self.assertTrue(b.is_valid())
            self.assertGreaterEqual(entry["depth"], 16)
            self.assertGreaterEqual(entry["nodes"], 2200000)
            moves = list(b.legal_moves)
            limit = chess.engine.Limit(time=0.28)
            move, record = repertoire.lookup(b, limit, 0.28, moves)
            self.assertEqual(record, entry)
            self.assertEqual(move.uci(), entry["pv"][0])
            self.assertIsNone(repertoire.lookup(b, limit, 0.28, [m for m in moves if m != move]))
            self.assertIsNone(repertoire.lookup(b, chess.engine.Limit(time=5), 5, moves))
            self.assertFalse(b.move_stack)
            for m in entry["pv"]:
                b.push_uci(m)

    def test_goal(self):
        self.assertEqual(goal.required_fraction(3793, 3793), 0.5)
        self.assertAlmostEqual(goal.required_fraction(4000, 3793), 0.767, places=3)
        self.assertAlmostEqual(
            goal.required_fraction(4000, 3793) + goal.required_fraction(3793, 4000), 1
        )

    def test_match(self):
        report = json.loads((goal.FOLDER / "report.json").read_text())
        self.assertEqual(goal.evaluate(goal.FOLDER / "trial.pgn"), report)

    def test_wins(self):
        import chess.pgn

        import board

        with (goal.FOLDER / "trial.pgn").open() as f:
            games = [chess.pgn.read_game(f) for _ in range(8)]
        lines = board.highlights("Beatrice-8.2.pgn")
        for g, line in zip((games[0], games[7]), lines, strict=True):
            self.assertTrue(g.end().board().is_checkmate())
            self.assertEqual(line, [m.uci() for m in g.mainline_moves()])
