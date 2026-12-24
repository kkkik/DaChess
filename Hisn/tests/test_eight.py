import json
import unittest

import chess.engine

import fusion
import partners
from hisn import Hisn
from strength import FOLDER, evaluate


class TestEight(unittest.TestCase):
    def test_budgets(self):
        for count in range(3, 6):
            for amount in range(count, 129):
                sizes = fusion.split(amount, count)
                self.assertEqual(sum(sizes), amount)
                self.assertEqual(len(sizes), count)
                self.assertTrue(min(sizes) >= 1)
        with self.assertRaises(ValueError):
            fusion.split(4, 5)

    def test_majority(self):
        a, b, c, d = list(chess.Board().legal_moves)[:4]
        self.assertIsNone(fusion.challenge([b, b, c, c], a, None))
        self.assertEqual(fusion.challenge([b, b, c, c], a, None, b), b)
        self.assertIsNone(fusion.challenge([b, c, d, a], a, None, c))
        self.assertIsNone(fusion.challenge([b, b, b, b], a, chess.engine.Mate(1)))
        self.assertEqual(fusion.challenge([a, b, b, b], a, None), b)

    @unittest.skipUnless(
        all(partners.executable(k).is_file() for k in partners.ASSETS), "requires all helpers"
    )
    def test_live(self):
        e = Hisn(threads=5, memory=96)
        self.addCleanup(e.close)
        self.assertEqual(len(e.panel.helpers), 4)
        e.use_book = False
        b = chess.Board()
        for size in (5, 3, 4, 5):
            e.panel.configure("Threads", str(size))
            output = []
            choice = e.choose(b, chess.engine.Limit(time=1.0), None, output.append)
            self.assertEqual(output[-1].split()[3], "fusion")
            self.assertEqual(len(output[-1].split()), 6 + size)
            self.assertEqual(choice.uci(), output[-1].split()[-1])
            self.assertFalse(b.move_stack)
        e.panel.configure("Threads", "1")
        self.assertFalse(e.panel.ready)

    def test_series(self):
        self.assertEqual(
            evaluate(FOLDER / "match.pgn"), json.loads((FOLDER / "report.json").read_text())
        )

    def test_confirmed_positions(self):
        import repertoire
        from hisn import ROOT

        data = json.loads((ROOT / "consensus.json").read_text())["entries"]
        reviews = json.loads((FOLDER / "reviews.json").read_text())
        self.assertEqual(len(data), 2)
        for key, rec in data.items():
            b = chess.Board(key)
            record = next(
                r for r in reviews if (r["round"], r["ply"]) == (rec["round"], rec["ply"])
            )
            self.assertGreaterEqual(record["delta_cp"], 20)
            chosen = repertoire.lookup(b, chess.engine.Limit(time=0.25), 0.25, list(b.legal_moves))[
                0
            ]
            self.assertEqual(chosen.uci(), record["selected"])
            self.assertGreaterEqual(rec["nodes"], 3000000)
            for m in rec["pv"]:
                b.push_uci(m)
