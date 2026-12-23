import threading
import unittest
from unittest.mock import patch

import chess
import chess.engine
import chess.syzygy

import fusion
import partners
import repertoire
import tables
from hisn import Hisn, executable
from search import Search, evaluate


class BookTests(unittest.TestCase):
    def test_lines(self):
        self.assertGreaterEqual(len(repertoire.entries()), 132)
        for epd, entry in repertoire.entries().items():
            b = chess.Board(epd)
            self.assertTrue(b.is_valid())
            self.assertGreaterEqual(entry["nodes"], 1_000_000)
            for m in entry["pv"]:
                b.push_uci(m)

    def test_limits_and_restrictions(self):
        b = chess.Board()
        moves = list(b.legal_moves)
        fast = chess.engine.Limit(time=0.5)
        preferred, _ = repertoire.lookup(b, fast, 0.5, moves)
        self.assertIsNone(repertoire.lookup(b, fast, 0.5, [m for m in moves if m != preferred]))
        for bound in [None, chess.engine.Limit(nodes=5000), chess.engine.Limit(depth=8)]:
            self.assertIsNone(repertoire.lookup(b, bound, 0.5, moves))
        self.assertIsNone(repertoire.lookup(b, fast, 5, moves))
        self.assertEqual(b.fen(), chess.STARTING_FEN)

    def test_lesson(self):
        item = next((f, r) for f, r in repertoire.entries().items() if "played" in r)
        b = chess.Board(item[0])
        result = repertoire.lookup(b, chess.engine.Limit(time=0.1), 0.1, list(b.legal_moves))
        self.assertNotEqual(result[0].uci(), item[1]["played"])
        self.assertGreaterEqual(item[1]["cp"] - item[1]["previous_cp"], 20)

    def test_mirror_static(self):
        b = chess.Board()
        for san in ["e4", "c5", "Nf3", "d6", "Bb5+", "Nc6", "O-O"]:
            b.push_san(san)
            self.assertEqual(evaluate(b), evaluate(b.mirror()))

    def test_alpha_beta_restores_after_halt(self):
        b = chess.Board()
        s = Search(threading.Event(), 10, 700)
        self.assertIn(s.choose(b, list(b.legal_moves), 6, lambda _: None), b.legal_moves)
        self.assertFalse(b.move_stack)
        self.assertEqual(s.nodes, 700)
        self.assertTrue(s.static)


class FusionTests(unittest.TestCase):
    def test_total_resources(self):
        for value in range(3, 129):
            self.assertEqual(sum(fusion.split(value)), value)
            self.assertGreaterEqual(min(fusion.split(value)), 1)

    def test_decisions(self):
        a, b, c = list(chess.Board().legal_moves)[:3]
        self.assertEqual(fusion.challenge([b, b], a, chess.engine.Cp(55)), b)
        for votes in ([], [b], [a, b], [b, c]):
            self.assertIsNone(fusion.challenge(votes, a, None))
        self.assertIsNone(fusion.challenge([b, b], a, chess.engine.Mate(4)))

    def test_unsupported_machine(self):
        with patch("platform.machine", return_value="unknown"):
            self.assertIsNone(partners.variant("reckless", "auto"))

    def test_corrupt_tables(self):
        with self.assertRaises(ValueError):
            tables.install(b"broken")

    @unittest.skipUnless(tables.available(), "Run tables.py")
    def test_winning_and_drawing_moves(self):
        with chess.syzygy.open_tablebase(str(tables.DIRECTORY)) as tb:
            for fen in ["2Q5/4k3/8/8/8/5p2/8/5K2 w - - 0 1", "8/8/8/8/8/8/2Qk4/K7 b - - 0 1"]:
                b = chess.Board(fen)
                pool, score = tables.candidates(tb, b, list(b.legal_moves))
                self.assertEqual(score, tb.probe_wdl(b))
                for move in pool:
                    b.push(move)
                    self.assertEqual(-tb.probe_wdl(b), score)
                    b.pop()
                self.assertEqual(b.fen(), fen)
                b.halfmove_clock = 98
                self.assertIsNone(tables.candidates(tb, b, list(b.legal_moves)))

    @unittest.skipUnless(
        executable() and all(partners.executable(key).is_file() for key in partners.ASSETS),
        "Install all engines",
    )
    def test_three_live_engines(self):
        e = Hisn(threads=3, memory=96)
        self.addCleanup(e.close)
        self.assertTrue(e.panel.ready, e.panel.error)
        b = chess.Board()
        e.use_book = False
        messages = []
        limit = chess.engine.Limit(time=0.4)
        e.prepare_reply(b, 1)
        chosen = e.choose(b, limit, None, messages.append)
        self.assertIsNone(e.background)
        self.assertEqual(limit.time, 0.4)
        self.assertIn(chosen, b.legal_moves)
        report = next(line for line in messages if line.startswith("info string Hisn fusion"))
        self.assertEqual(len(report.split()), 9)
        for proposal in report.split()[4:7]:
            self.assertIn(b.parse_uci(proposal), b.legal_moves)
        self.assertEqual(chosen.uci(), report.split()[-1])
        e.panel.configure("Fusion", "false")
        self.assertFalse(e.panel.ready)
        e.panel.configure("Fusion", "true")
        self.assertTrue(e.panel.ready)
        e.panel.configure("Threads", "1")
        self.assertFalse(e.panel.ready)
