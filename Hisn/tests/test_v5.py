import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import chess
import chess.engine

import five
import hisn
import tables
from clock_match import FRESH
from hisn import ROOT


class VersionFiveTests(unittest.TestCase):
    def test_files_complete(self):
        checksums = five.manifest()
        self.assertEqual(len(checksums), 220)
        for value in checksums.values():
            self.assertEqual(len(bytes.fromhex(value)), 32)

    def test_preserve_valid_table_after_interruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "KRpvKR.rtbw"
            digest = hashlib.sha256(b"complete").hexdigest()
            five.copy_verified(io.BytesIO(b"complete"), path, digest)
            with self.assertRaises(ValueError):
                five.copy_verified(io.BytesIO(b"partial"), path, digest)
            self.assertEqual(path.read_bytes(), b"complete")

    def test_history_increment_and_takeback(self):
        codes = ["startpos", "moves", "g1f3", "g8f6", "f3g1", "f6g8"]
        old = hisn.position(codes[:-2])
        extended = hisn.advance(old, codes)
        self.assertTrue(extended.is_repetition(2))
        self.assertEqual(old.ply(), 2)
        self.assertEqual(hisn.advance(extended, codes[:-2]).fen(), old.fen())
        self.assertEqual(hisn.advance(extended, ["startpos", "moves", "e2e4"]).ply(), 1)
        with self.assertRaises(ValueError):
            hisn.advance(extended, codes + ["0000"])
        self.assertEqual(extended.ply(), 4)

    def test_prediction_never_changes_game(self):
        engine = hisn.Hisn(solo=True)
        self.addCleanup(engine.close)
        engine.sf = Mock()
        b = chess.Board()
        engine.prediction = (b.fen(), b.parse_san("e4"))
        engine.prepare_reply(b, 120)
        target, limit = engine.sf.analysis.call_args.args
        self.assertEqual(target.peek().uci(), "e2e4")
        self.assertEqual(limit.time, 30)
        self.assertEqual(b.ply(), 0)
        b.push_san("d4")
        engine.prepare_reply(b, 15)
        self.assertEqual(engine.sf.analysis.call_args.args[0].fen(), b.fen())

    def test_only_forced_reply(self):
        engine = hisn.Hisn(solo=True)
        self.addCleanup(engine.close)
        # Cover the fast path with exactly one legal move.
        b = chess.Board("8/8/8/8/8/1k6/r7/K7 w - - 0 1")
        moves = list(b.legal_moves)
        self.assertEqual(len(moves), 1)
        log = []
        self.assertEqual(
            engine.choose(b, chess.engine.Limit(white_clock=1, black_clock=1), None, log.append),
            moves[0],
        )
        self.assertIn("only legal reply", log[0])

    def test_fresh_starts_outside_shipped_book(self):
        positions = set()
        for name in ("repertoire", "trio", "continuations", "lessons", "defense"):
            positions.update(json.loads((ROOT / (name + ".json")).read_text())["entries"])
        starts = set()
        for line in FRESH:
            b = chess.Board()
            for move in line.split():
                b.push_san(move)
            self.assertNotIn(b.epd(), positions)
            starts.add(b.epd())
        self.assertEqual(len(starts), 12)

    def test_rook_ending(self):
        engine = hisn.Hisn(solo=True)
        self.addCleanup(engine.close)
        if engine.coverage != 5:
            self.skipTest("Run five.py for five-piece endgames")
        b = chess.Board("2R4K/2r5/7P/8/8/8/8/k7 w - - 0 1")
        before = b.fen()
        allowed, wdl = tables.candidates(engine.tb, b, list(b.legal_moves))
        self.assertEqual(wdl, 2)
        self.assertEqual(b.fen(), before)
        for move in allowed:
            b.push(move)
            self.assertEqual(engine.tb.probe_wdl(b), -2)
            b.pop()
