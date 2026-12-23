import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import chess
import chess.engine
import chess.pgn

import board
import build_backend
import fusion
import install
import repertoire
from hisn import ROOT, Hisn


class VersionFourTests(unittest.TestCase):
    def test_time_routing(self):
        limit = chess.engine.Limit
        self.assertTrue(fusion.eligible(limit(time=0.25), None, 20))
        self.assertFalse(fusion.eligible(limit(time=1), [], 20))
        self.assertFalse(fusion.eligible(limit(time=1), None, 1))
        for kind in [
            None,
            limit(time=0.24),
            limit(white_clock=6, black_clock=6),
            limit(time=5, white_clock=10),
            limit(time=1, nodes=1000),
        ]:
            self.assertFalse(fusion.eligible(kind, None, 20))

    def test_restore_all_threads(self):
        main = Mock()
        with patch.dict("os.environ", {"HISN_CLOCK_ONLY": "1"}):
            panel = fusion.Panel(main, 8, 96, None)
        panel.others = [Mock(), Mock()]
        self.assertTrue(panel.route(True))
        self.assertEqual(fusion.split(8), (6, 1, 1))
        main.configure.assert_called_with({"Threads": 6, "Hash": 64})
        self.assertFalse(panel.route(False))
        main.configure.assert_called_with({"Threads": 8, "Hash": 96})

    def test_first_move_coverage(self):
        b = chess.Board()
        for m in list(b.legal_moves):
            b.push(m)
            self.assertIsNotNone(
                repertoire.lookup(b, chess.engine.Limit(time=0.2), 0.2, list(b.legal_moves))
            )
            b.pop()

    def test_offline_proposals(self):
        data = json.loads((ROOT / "trio.json").read_text())["entries"]
        self.assertEqual(len(data), 101)
        for fen, record in data.items():
            b = chess.Board(fen)
            first, a, c = record["proposals"]
            for move in (first, a, c):
                self.assertIn(b.parse_uci(move), b.legal_moves)
            if first != record["pv"][0]:
                self.assertEqual(a, c)
                self.assertEqual(a, record["pv"][0])
                self.assertGreaterEqual(record["nodes"], 2400000)

    def test_export_game(self):
        e = Hisn(solo=True)
        self.addCleanup(e.close)
        moves = ["f2f3", "e7e5", "g2g4", "d8h4"]
        result = board.state(e, {"moves": moves, "seconds": 5, "human": "w", "export": True})
        g = chess.pgn.read_game(io.StringIO(result["pgn"]))
        self.assertEqual(g.headers["Black"], e.name())
        self.assertEqual(g.headers["Result"], "0-1")
        self.assertEqual([m.uci() for m in g.mainline_moves()], moves)
        self.assertTrue(g.end().board().is_checkmate())

    def test_pinned_source(self):
        self.assertEqual(install.DEV_DIGESTS.keys(), install.DIGESTS.keys())
        self.assertIn(build_backend.COMMIT[:8], install.DEV_RELEASE)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "archive"
            with self.assertRaises(ValueError):
                build_backend.verified_copy(
                    io.BytesIO(b"wrong archive"), dest, build_backend.SOURCE_SHA
                )
            self.assertFalse(dest.exists())
