import os
import threading
import unittest
from unittest.mock import patch

import chess
import chess.engine
import chess.syzygy

import hisn
import six_tables
import tables
from search import Search


class VersionSixTests(unittest.TestCase):
    def test_quiet_mate_in_two(self):
        b = chess.Board("7k/1Q6/2p5/4K3/8/8/8/8 w - - 0 1")
        original = b.fen()
        s = Search(threading.Event(), 2)
        self.assertIsNone(s.solve(b, list(b.legal_moves), 5))
        pv = s.solve(b, list(b.legal_moves), 5, quiet=True)
        self.assertEqual(b.fen(), original)
        self.assertFalse(b.gives_check(pv[0]))
        b.push(pv[0])
        self.assertFalse(b.is_game_over())
        for reply in list(b.legal_moves):
            b.push(reply)
            self.assertTrue(any(self.mates(b, m) for m in list(b.legal_moves)))
            b.pop()

    @staticmethod
    def mates(b, m):
        copy = b.copy()
        copy.push(m)
        return copy.is_checkmate()

    def test_stalemate_not_mate(self):
        b = chess.Board("7k/8/5K2/8/8/8/6Q1/8 w - - 0 1")
        m = b.parse_san("Qg6")
        self.assertIsNone(Search(threading.Event(), 1).solve(b, [m], 3, quiet=True))
        b.push(m)
        self.assertTrue(b.is_stalemate())

    def test_draw_claim_stops_quiet_proof(self):
        b = chess.Board("7k/1Q6/2p5/4K3/8/8/8/8 w - - 98 54")
        self.assertIsNone(
            Search(threading.Event(), 1).solve(b, [b.parse_san("Kf6")], 3, quiet=True)
        )

    def test_compaction_retains_repetitions(self):
        b = chess.Board()
        for move in [
            "e4",
            "d5",
            "exd5",
            "Qxd5",
            "Nc3",
            "Qd8",
            "Nb1",
            "Qd5",
            "Nc3",
            "Qd8",
            "Nb1",
            "Qd5",
        ]:
            b.push_san(move)
        short = hisn.compact_position(b)
        self.assertEqual(short.fen(), b.fen())
        self.assertEqual(short.ply(), b.ply())
        self.assertTrue(short.is_repetition(3))
        self.assertEqual(len(short.move_stack), 8)

    def test_compaction_retains_en_passant(self):
        b = chess.Board()
        for m in ["e4", "Nf6", "e5", "d5"]:
            b.push_san(m)
        short = hisn.compact_position(b)
        self.assertEqual(short.fen(), b.fen())
        self.assertTrue(short.has_legal_en_passant())
        self.assertFalse(short.move_stack)

    def test_six_manifest(self):
        self.assertEqual(len(six_tables.manifest()), 20)
        for name in six_tables.CLASSES:
            self.assertIn(name, set(chess.syzygy.tablenames(piece_count=6)))
            self.assertNotIn("P", name)
            self.assertTrue(all(len(dep) < 7 for dep in chess.syzygy.dependencies(name)))

    def test_no_six_without_five(self):
        with chess.syzygy.Tablebase() as tb:
            self.assertEqual(six_tables.attach(tb), 0)

    def test_six_probe(self):
        with patch.dict(os.environ, {"HISN_TABLE_LIMIT": "6"}):
            e = hisn.Hisn(solo=True)
        self.addCleanup(e.close)
        if not e.six_count:
            self.skipTest("Install six_tables.py")
        b = chess.Board("6K1/8/8/8/2b5/2B4B/3b4/3k4 w - - 0 1")
        moves, wdl = tables.candidates(e.tb, b, list(b.legal_moves))
        self.assertEqual(wdl, 0)
        self.assertLess(len(moves), b.legal_moves.count())
        before = b.fen()
        chosen = e.choose(
            b, chess.engine.Limit(white_clock=0.2, black_clock=0.2), None, lambda _: None
        )
        self.assertIn(chosen, moves)
        self.assertEqual(b.fen(), before)

    def test_limit_to_five(self):
        with patch.dict(os.environ, {"HISN_TABLE_LIMIT": "5"}):
            e = hisn.Hisn(solo=True)
        self.addCleanup(e.close)
        self.assertEqual(e.six_count, 0)
        b = chess.Board("6K1/8/8/8/2b5/2B4B/3b4/3k4 w - - 0 1")
        self.assertIsNone(tables.candidates(e.tb, b, list(b.legal_moves)))

    def test_sample_rating(self):
        from rating import elo, sign_test

        self.assertEqual(elo(16, 32), 0)
        self.assertAlmostEqual(elo(16.5, 32), -elo(15.5, 32))
        self.assertIsNone(elo(1, 1))
        self.assertEqual(sign_test([1] * 15 + [1.5]), (1, 0, 1.0))
        self.assertEqual(sign_test([0, 0, 0, 0]), (0, 4, 0.125))
