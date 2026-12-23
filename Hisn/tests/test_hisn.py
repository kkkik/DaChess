import io
import random
import sys
import threading
import unittest
from unittest.mock import patch

import chess
import chess.engine

import endings
import hisn
import install
from search import Search

PUZZLE = "8/2p2k1p/3Q4/K7/4R3/8/8/8 w - - 0 1"


class Core(unittest.TestCase):
    def test_history(self):
        b = hisn.position(["startpos", "moves", "g1f3", "g8f6", "f3g1", "f6g8"])
        self.assertTrue(b.is_repetition(2))
        for bad in ("startpos moves e2e5", "startpos moves 0000", "fen 8/8/8/8/8/8/8/8 w - - 0 1"):
            with self.assertRaises(ValueError):
                hisn.position(bad.split())

    def test_limits(self):
        limit, roots = hisn.limits(
            ["wtime", "20000", "binc", "500", "searchmoves", "e2e4", "d2d4", "depth", "8"],
            chess.Board(),
        )
        self.assertEqual((limit.white_clock, limit.black_inc, limit.depth), (20, 0.5, 8))
        self.assertEqual([m.uci() for m in roots], ["e2e4", "d2d4"])

    def test_forced_mate_both_defenses(self):
        b = chess.Board(PUZZLE)
        line = Search(threading.Event(), 1).solve(b, list(b.legal_moves), 3)
        self.assertEqual(b.fen(), PUZZLE)
        self.assertEqual(len(line), 3)
        b.push(line[0])
        self.assertEqual(b.legal_moves.count(), 2)
        for reply in list(b.legal_moves):
            b.push(reply)
            self.assertTrue(any(is_mate(b, move) for move in b.legal_moves))
            b.pop()

    def test_claim_blocks_proof(self):
        b = chess.Board(PUZZLE.replace("0 1", "98 1"))
        self.assertIsNone(Search(threading.Event(), 1).solve(b, list(b.legal_moves), 3))

    def test_fallback_capture_and_budget(self):
        b = chess.Board("4k3/8/8/8/8/8/4q3/4K3 w - - 0 1")
        s = Search(threading.Event(), 1, 100)
        self.assertEqual(s.choose(b, list(b.legal_moves), 3, lambda _: None).uci(), "e1e2")
        self.assertLessEqual(s.nodes, 100)
        self.assertFalse(b.move_stack)

    def test_bad_archive(self):
        with self.assertRaisesRegex(ValueError, "checksum"):
            install.install(next(iter(install.DIGESTS)), io.BytesIO(b"invalid"))

    def test_public_install_names(self):
        for os_name, machine in [("Windows", "AMD64"), ("Linux", "x86_64"), ("Darwin", "arm64")]:
            with (
                patch("platform.system", return_value=os_name),
                patch("platform.machine", return_value=machine),
            ):
                self.assertIn(install.archive_name(), install.DIGESTS)


def is_mate_after_line(board, pv):
    after = board.copy()
    for move in pv:
        after.push(move)
    return after.is_checkmate()


def is_mate(board, move):
    after = board.copy()
    after.push(move)
    return after.is_checkmate()


@unittest.skipUnless(all(endings.load(kind) for kind in endings.NAMES), "Run endings.py first")
class Endings(unittest.TestCase):
    def test_longest_lines_both_colors(self):
        for fen, plies in [
            ("8/8/8/8/4k3/8/1Q6/K7 b - - 0 1", 20),
            ("8/8/8/8/8/8/1Rk5/K7 b - - 0 1", 32),
        ]:
            for b in [chess.Board(fen), chess.Board(fen).mirror()]:
                for remaining in range(plies, 0, -1):
                    move, score = endings.solve(b, list(b.legal_moves))
                    self.assertIn(move, b.legal_moves)
                    self.assertEqual(abs(score), remaining)
                    b.push(move)
                self.assertTrue(b.is_checkmate())

    def test_capture_and_fifty_move_rule(self):
        b = chess.Board("8/8/8/8/8/8/2Qk4/K7 b - - 0 1")
        self.assertEqual(endings.solve(b, list(b.legal_moves)), (chess.Move.from_uci("d2c2"), 0))
        b = chess.Board("8/8/8/8/4k3/8/1Q6/K7 b - - 99 1")
        self.assertIsNone(endings.solve(b, list(b.legal_moves)))

    def test_random_successors_match_dtm(self):
        rng = random.Random(193)
        for piece in endings.NAMES:
            table = endings.load(piece)
            for _ in range(1000):
                k, slider, bare = rng.sample(range(64), 3)
                board = chess.Board(None)
                board.set_piece_at(k, chess.Piece(chess.KING, chess.WHITE))
                board.set_piece_at(slider, chess.Piece(piece, chess.WHITE))
                board.set_piece_at(bare, chess.Piece(chess.KING, chess.BLACK))
                board.turn = bool(rng.getrandbits(1))
                if not board.is_valid():
                    continue
                value = table[endings.index(k, slider, bare, not board.turn)]
                if board.is_game_over():
                    self.assertEqual(value, int(board.is_checkmate()))
                else:
                    move, score = endings.solve(board, list(board.legal_moves))
                    self.assertIn(move, board.legal_moves)
                    self.assertEqual(value, abs(score) + 1 if score else 0, board.fen())


class Protocol(unittest.TestCase):
    def engine(self, *flags):
        engine = chess.engine.SimpleEngine.popen_uci(
            [sys.executable, str(hisn.ROOT / "hisn.py"), *flags], timeout=5
        )
        self.addCleanup(engine.quit)
        return engine

    def test_solo_limits_and_stop(self):
        e = self.engine("--solo")
        b = chess.Board()
        only = b.parse_san("Nf3")
        result = e.play(b, chess.engine.Limit(nodes=100), root_moves=[only])
        self.assertEqual(result.move, only)
        with e.analysis(b) as analysis:
            self.assertTrue(analysis.get())
            analysis.stop()
            self.assertIn(analysis.wait().move, b.legal_moves)
        e.ping()

    def test_special_moves(self):
        e = self.engine("--solo")
        for fen, uci in [
            ("4k3/P7/8/8/8/8/8/4K3 w - - 0 1", "a7a8n"),
            ("4k3/8/8/8/8/8/8/4K2R w K - 0 1", "e1g1"),
            ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 2", "e5d6"),
        ]:
            b = chess.Board(fen)
            only = b.parse_uci(uci)
            self.assertEqual(e.play(b, chess.engine.Limit(depth=2), root_moves=[only]).move, only)

    @unittest.skipUnless(hisn.executable(), "Install Stockfish first")
    def test_full_mode(self):
        e = self.engine()
        self.assertIn("Stockfish", e.id["name"])
        e.configure({"Threads": 1, "Hash": 16})
        b = chess.Board()
        for limit in [
            chess.engine.Limit(depth=6),
            chess.engine.Limit(nodes=5000),
            chess.engine.Limit(white_clock=1, black_clock=1),
        ]:
            result = e.play(b, limit, info=chess.engine.INFO_ALL)
            self.assertIn(result.move, b.legal_moves)
            self.assertIn("score", result.info)
            b.push(result.move)
        with e.analysis(b) as analysis:
            self.assertTrue(analysis.get())
            analysis.stop()
            self.assertIn(analysis.wait().move, b.legal_moves)
        e.ping()
        b = chess.Board(PUZZLE)
        result = e.play(b, chess.engine.Limit(time=0.5), info=chess.engine.INFO_ALL)
        self.assertEqual(result.info["score"].white().mate(), 2)
        self.assertTrue(is_mate_after_line(b, result.info["pv"]))

    def test_checkmate(self):
        e = self.engine("--solo")
        b = hisn.position(["startpos", "moves", "f2f3", "e7e5", "g2g4", "d8h4"])
        self.assertTrue(b.is_checkmate())
        self.assertFalse(e.play(b, chess.engine.Limit(time=0.1)).move)


if __name__ == "__main__":
    unittest.main()
