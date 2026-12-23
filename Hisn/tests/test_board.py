import unittest

import chess

from board import state
from hisn import Hisn


class Game(unittest.TestCase):
    def setUp(self):
        self.engine = Hisn(solo=True)
        self.addCleanup(self.engine.close)

    def test_round_trip(self):
        moves = ["f2f3", "e7e5", "g2g4"]
        out = state(self.engine, {"moves": moves, "seconds": 1, "think": True})
        self.assertEqual(out["moves"][-1], "d8h4")
        self.assertEqual(out["result"], "0-1")
        self.assertEqual(out["san"][-1], "Qh4#")
        self.assertEqual(out["pieces"]["h4"], "q")
        self.assertFalse(out["legal"])
        self.assertEqual(moves, ["f2f3", "e7e5", "g2g4"])

    def test_legal_moves(self):
        out = state(self.engine, {"moves": [], "seconds": 5})
        self.assertEqual(set(out["legal"]), {m.uci() for m in chess.Board().legal_moves})

    def test_reject_bad_input(self):
        for moves, seconds in [(["e2e5"], 5), ([], 50000), (["0000"], 1)]:
            with self.assertRaises(ValueError):
                state(self.engine, {"moves": moves, "seconds": seconds})
