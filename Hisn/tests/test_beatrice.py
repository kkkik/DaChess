import json
import unittest

import chess
import chess.engine
import chess.pgn

import board
import fusion
import hisn
import lineage
import panel_match
import performance
import repertoire


class BeatriceTests(unittest.TestCase):
    def test_name(self):
        e = hisn.Hisn(solo=True)
        self.addCleanup(e.close)
        self.assertEqual(e.name(), "Hisn 8.0.1 Beatrice Solo")

    def test_direct_mate_and_restoration(self):
        start = chess.Board()
        for move in ["f3", "e5", "g4"]:
            start.push_san(move)
        mate = start.parse_san("Qh4#")
        before = start.fen(), start.move_stack.copy()
        self.assertEqual(hisn.mate_now(start, list(start.legal_moves)), mate)
        self.assertIsNone(hisn.mate_now(start, [m for m in start.legal_moves if m != mate]))
        self.assertEqual((start.fen(), start.move_stack), before)

    def test_mate_on_promotion(self):
        game = board.highlights()[0]
        b = chess.Board()
        for m in game[:-1]:
            b.push_uci(m)
        mate = b.parse_uci(game[-1])
        self.assertEqual(hisn.mate_now(b, [mate]), mate)
        self.assertIsNotNone(mate.promotion)
        self.assertFalse(b.is_checkmate())

    def test_special_mates(self):
        # Rook checks from castling, an uncovered line and two blockers removed.
        for fen, uci in [
            ("5k2/4p1p1/3N3N/8/8/8/8/4K2R w K - 0 1", "e1g1"),
            ("5k2/4p1p1/3N3N/8/5B2/8/8/4KR2 w - - 0 1", "f4c1"),
            ("5N2/5N2/8/R2pP2k/8/7K/8/8 w - d6 0 2", "e5d6"),
        ]:
            b = chess.Board(fen)
            self.assertTrue(b.is_valid())
            m = b.parse_uci(uci)
            self.assertTrue(b.san(m).endswith("#"))
            self.assertEqual(hisn.mate_now(b, [m]), m)
            self.assertEqual(b.fen(), fen)

    def test_fast_mate_replay(self):
        positions = mates = 0
        for rival in performance.RIVALS:
            with (performance.DIRECTORY / (rival + ".pgn")).open(encoding="utf-8") as f:
                while game := chess.pgn.read_game(f):
                    b = game.board()
                    for node in game.mainline():
                        if node.emt() is not None:
                            positions += 1
                            m = hisn.mate_now(b, list(b.legal_moves))
                            if m:
                                mates += 1
                                self.assertTrue(b.san(m).endswith("#"))
                            self.assertEqual(m is not None, b.san(node.move).endswith("#"))
                        b.push(node.move)
        self.assertEqual((positions, mates), (9767, 21))

    def test_reconciliation(self):
        data = json.loads((hisn.ROOT / "lineage.json").read_text(encoding="utf-8"))
        total, joint = lineage.votes()
        self.assertEqual((total, len(joint)), (184, 52))
        self.assertEqual(total, data["games"])
        self.assertEqual(set(joint), set(data["entries"]) | set(data["rejected"]))
        self.assertTrue(set(data["entries"]).isdisjoint(data["rejected"]))
        self.assertEqual(len(data["entries"]), 9)
        covered = set()
        for status in ("entries", "rejected"):
            for epd, rec in data[status].items():
                b = chess.Board(epd)
                self.assertEqual([list(p) for p in joint[epd]], rec["versions"])
                self.assertEqual(rec["verified"], status == "entries")
                for _, m in rec["versions"]:
                    self.assertIn(m, rec["scores"])
                for m in rec["scores"]:
                    self.assertIn(b.parse_uci(m), b.legal_moves)
                copy = b.copy()
                for m in rec["pv"]:
                    copy.push_uci(m)
                if not rec["verified"]:
                    self.assertIsNone(repertoire.advisor(b, list(b.legal_moves)))
                    continue
                covered.update(v for v, _ in rec["versions"])
                self.assertEqual(max(rec["scores"].values()), rec["cp"])
                self.assertEqual(rec["scores"][rec["pv"][0]], rec["cp"])
                legal = list(b.legal_moves)
                limit = chess.engine.Limit(time=0.12)
                best = b.parse_uci(rec["pv"][0])
                self.assertEqual(repertoire.lookup(b, limit, 0.12, legal)[0], best)
                self.assertEqual(repertoire.advisor(b, legal), best)
                self.assertIsNone(repertoire.advisor(b, [m for m in legal if m != best]))
                self.assertIsNone(repertoire.lookup(b, limit, 4, legal))
                self.assertFalse(b.move_stack)
                b.halfmove_clock = 75
                self.assertIsNone(repertoire.advisor(b, legal))
        self.assertEqual(covered, {f"{v}.0" for v in range(1, 7)})

    def test_history_needs_live_support(self):
        a, b, c, d = list(chess.Board().legal_moves)[:4]
        self.assertIsNone(fusion.challenge([b, c], a, None, d))
        self.assertIsNone(fusion.challenge([a, b], a, None, b))
        self.assertIsNone(fusion.challenge([b], a, None, b))
        self.assertIsNone(fusion.challenge([b, c], a, chess.engine.Mate(3), b))
        self.assertEqual(fusion.challenge([b, c], a, None, c), c)
        self.assertEqual(fusion.challenge([b, b], a, None, c), b)

    def test_panel_games(self):
        counts = {"votes": 0, "reviewed": 0, "changed": 0, "history": 0}
        fixed = panel_match.start_board(panel_match.OPENING).move_stack
        with (performance.DIRECTORY / "panel.pgn").open(encoding="utf-8") as f:
            for i in range(6):
                g = chess.pgn.read_game(f)
                self.assertIsNotNone(g)
                self.assertFalse(g.errors)
                home = i % 2 == 0
                self.assertEqual(g.headers["Round"], str(i + 1))
                self.assertEqual(
                    g.headers["Black" if home else "White"],
                    list(performance.RIVALS.values())[i // 2],
                )
                self.assertEqual(g.headers["Fusion"], "on")
                self.assertEqual(g.headers["MoveTimeMs"], str(panel_match.MS))
                b = g.board()
                for n in g.mainline():
                    self.assertIn(n.move, b.legal_moves)
                    if b.ply() < len(fixed):
                        self.assertEqual(n.move, fixed[b.ply()])
                    else:
                        self.assertIsNotNone(n.emt())
                    if "Hisn lineage" in n.comment:
                        counts["history"] += 1
                        self.assertEqual(b.turn, home)
                        self.assertEqual(repertoire.advisor(b, list(b.legal_moves)), n.move)
                    if "Hisn fusion " in n.comment:
                        counts["votes"] += 1
                        self.assertEqual(b.turn, home)
                        a, x, y, mode, z = n.comment.split("Hisn fusion ")[1].split()
                        for proposal in [a, x, y, z]:
                            self.assertIn(b.parse_uci(proposal), b.legal_moves)
                        self.assertEqual(z, n.move.uci())
                        if mode == "verified":
                            counts["reviewed"] += 1
                            counts["changed"] += a != z
                            rival = fusion.challenge(
                                [b.parse_uci(x), b.parse_uci(y)],
                                b.parse_uci(a),
                                None,
                                repertoire.advisor(b, list(b.legal_moves)),
                            )
                            self.assertIsNotNone(rival)
                            self.assertIn(z, [a, rival.uci()])
                        else:
                            self.assertEqual(mode, "agreement" if a in (x, y) else "anchor")
                            self.assertEqual(z, a)
                    b.push(n.move)
                self.assertEqual(b.result(claim_draw=True), g.headers["Result"])
                self.assertEqual(
                    b.outcome(claim_draw=True).termination.name, g.headers["Termination"]
                )
                self.assertEqual(g.headers["Result"], "1/2-1/2")
            self.assertIsNone(chess.pgn.read_game(f))
        self.assertEqual(counts, {"votes": 216, "reviewed": 15, "changed": 2, "history": 3})

    def test_expected_performance(self):
        anchors = list(performance.ANCHORS.values())
        for fraction in [0.01, 0.2, 0.5, 0.75, 0.99]:
            e = performance.estimate(fraction, anchors)
            self.assertAlmostEqual(performance.expected(e, anchors), fraction)
        for p in [0, 1]:
            with self.assertRaises(ValueError):
                performance.estimate(p, anchors)

    def test_rated_games(self):
        published = json.loads(
            (performance.DIRECTORY / "performance.json").read_text(encoding="utf-8")
        )
        self.assertEqual(performance.measure(), published)
        self.assertEqual(published["overall"], {"wins": 20, "draws": 74, "losses": 2, "points": 57})

    def test_replays_match_pgn(self):
        highlights = board.highlights()
        self.assertEqual(len(highlights), 3)
        for key, moves, round_no in zip(performance.RIVALS, highlights, (9, 20, 25), strict=True):
            with (performance.DIRECTORY / (key + ".pgn")).open(encoding="utf-8") as f:
                for _ in range(round_no):
                    game = chess.pgn.read_game(f)
            self.assertEqual([m.uci() for m in game.mainline_moves()], moves)
            self.assertTrue(game.end().board().is_checkmate())
