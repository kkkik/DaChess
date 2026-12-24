#!/usr/bin/env python3
"""Hisn — standard chess UCI engine, interactive player and FEN analyzer."""

import argparse
import copy
import logging
import os
import shutil
import sys
import threading
from pathlib import Path
from time import monotonic

import chess
import chess.engine

import endings
import fusion
import repertoire
import six_tables
import tables
from search import Search


# Engines sometimes announce thread counts or table discovery after readyok.
# Suppress only these out-of-search diagnostics on the terminal.
def diagnostic_filter(record):
    message = record.getMessage()
    return not (
        "Unexpected engine output: 'info string " in message
        and any(
            term in message
            for term in (
                "Using ",
                "Found ",
                "Loaded Syzygy",
                "set Hash",
                "set MoveOverhead",
                "hash initialisation of ",
            )
        )
    )


logging.getLogger("chess.engine").addFilter(diagnostic_filter)

VERSION = "8.2 Beatrice"
ROOT = Path(__file__).resolve().parent
DEFAULT_THREADS = min(8, os.cpu_count() or 1)


def executable():
    """The pinned stable release stays separate for reproducible reference games."""
    if os.getenv("HISN_STOCKFISH"):
        return os.environ["HISN_STOCKFISH"]
    local = ROOT / "bin" / ("stockfish.exe" if os.name == "nt" else "stockfish")
    if local.is_file():
        return str(local)
    return shutil.which("stockfish") or (
        "/usr/games/stockfish" if Path("/usr/games/stockfish").is_file() else None
    )


def search_executable():
    if os.getenv("HISN_STOCKFISH"):
        return os.environ["HISN_STOCKFISH"]
    dev = ROOT / "bin" / ("stockfish-dev.exe" if os.name == "nt" else "stockfish-dev")
    return str(dev) if dev.is_file() else executable()


def position(tokens):
    split = tokens.index("moves") if "moves" in tokens else len(tokens)
    if tokens[:split] == ["startpos"]:
        board = chess.Board()
    elif tokens[:1] == ["fen"]:
        board = chess.Board(" ".join(tokens[1:split]))
    else:
        raise ValueError("Expected startpos or fen")
    if not board.is_valid():
        raise ValueError("Invalid standard chess position")
    for code in tokens[split + 1 :]:
        if not board.push_uci(code):
            raise ValueError("Null move in game")
    return board


def advance(previous, tokens):
    """Reuse only an exact startpos prefix. Other roots and takebacks reparse."""
    if (
        previous is not None
        and tokens[:2] == ["startpos", "moves"]
        and previous.root().fen() == chess.STARTING_FEN
    ):
        prefix = [m.uci() for m in previous.move_stack]
        if tokens[2 : 2 + len(prefix)] == prefix:
            b = previous.copy()
            for code in tokens[2 + len(prefix) :]:
                if not b.push_uci(code):
                    raise ValueError("Null move in game")
            return b
    return position(tokens)


def limits(tokens, board):
    args, roots = {}, None
    fields = {
        "wtime": "white_clock",
        "btime": "black_clock",
        "winc": "white_inc",
        "binc": "black_inc",
        "movetime": "time",
        "nodes": "nodes",
        "depth": "depth",
        "mate": "mate",
        "movestogo": "remaining_moves",
    }
    i = 0
    while i < len(tokens):
        key = tokens[i]
        i += 1
        if key == "searchmoves":
            roots = []
            while i < len(tokens) and tokens[i] not in fields and tokens[i] != "infinite":
                move = board.parse_uci(tokens[i])
                if not move:
                    raise ValueError("Invalid search move")
                roots.append(move)
                i += 1
        elif key in fields:
            n = max(0, int(tokens[i]))
            i += 1
            args[fields[key]] = n / 1000 if key.endswith(("time", "inc")) else max(1, n)
    limit = chess.engine.Limit(**args) if args and "infinite" not in tokens else None
    return limit, roots


def clock(limit, turn):
    if limit is None:
        return float("inf")
    if limit.time is not None:
        return limit.time
    bank = limit.white_clock if turn else limit.black_clock
    inc = limit.white_inc if turn else limit.black_inc
    if bank is None:
        return float("inf")
    return max(0, min(bank * 0.4, bank / (limit.remaining_moves or 30) + (inc or 0) * 0.75) - 0.02)


def compact_position(board):
    """Pawn moves and captures prevent any earlier position from recurring."""
    if len(board.move_stack) > board.halfmove_clock:
        return board.copy(stack=board.halfmove_clock)
    return board


def mate_now(board, moves):
    """Confirm immediate mates without searching every legal child.

    Possible checks are direct attacks, uncovered sliding attacks, en passant
    removing a second blocker or a rook check during castling. Always push a
    candidate and test it against every legal evasion before returning.
    """
    king = board.king(not board.turn)
    if king is None:
        return None
    straights = chess.BB_RANKS[king // 8] | chess.BB_FILES[king % 8]
    diagonals = chess.BB_DIAG_ATTACKS[king][0]
    checks = (
        0,
        chess.BB_PAWN_ATTACKS[not board.turn][king],
        chess.BB_KNIGHT_ATTACKS[king],
        diagonals,
        straights,
        diagonals | straights,
        0,
    )
    ours = board.occupied_co[board.turn]
    sliders = (
        (straights & (board.rooks | board.queens)) | (diagonals & (board.bishops | board.queens))
    ) & ours
    uncover = 0
    for square in chess.scan_forward(sliders):
        between = chess.between(king, square) & board.occupied
        if between.bit_count() == 1:
            uncover |= between & ours
    for move in moves:
        kind = move.promotion or board.piece_type_at(move.from_square)
        if (
            chess.BB_SQUARES[move.to_square] & checks[kind]
            or chess.BB_SQUARES[move.from_square] & uncover
            or (kind == chess.PAWN and move.to_square == board.ep_square)
            or (kind == chess.KING and board.is_castling(move))
        ):
            board.push(move)
            try:
                if board.is_checkmate():
                    return move
            finally:
                board.pop()
    return None


def info_line(info, turn):
    parts = ["info"]
    for key in ("depth", "seldepth", "nodes", "nps", "hashfull", "tbhits"):
        if key in info:
            parts.extend([key, str(info[key])])
    if "time" in info:
        parts.extend(["time", str(round(1000 * info["time"]))])
    if "score" in info:
        score = info["score"].pov(turn)
        parts.extend(
            [
                "score",
                "mate" if score.is_mate() else "cp",
                str(score.mate() if score.is_mate() else score.score()),
            ]
        )
        for key in ("lowerbound", "upperbound"):
            if info.get(key):
                parts.append(key)
    if info.get("pv"):
        parts.append("pv")
        parts.extend(m.uci() for m in info["pv"])
    return " ".join(parts)


class Hisn:
    def __init__(self, solo=False, threads=DEFAULT_THREADS, memory=256):
        self.sf = None
        self.background = None
        self.use_book = True
        self.fusion_min_ms = 1000
        self.tb = chess.syzygy.open_tablebase(str(tables.DIRECTORY)) if tables.available() else None
        self.coverage = tables.coverage(self.tb)
        self.six_count = six_tables.attach(self.tb) if os.getenv("HISN_TABLE_LIMIT") != "5" else 0
        self.table_path = str(tables.DIRECTORY) if self.tb else None
        if self.six_count:
            self.table_path += os.pathsep + str(six_tables.FOLDER)
        self.prediction = None
        self.game = 0
        self.stop = threading.Event()
        self.analysis = None
        self.worker = None
        self.board = chess.Board()
        self.error = ""
        path = None if solo else search_executable()
        fallback = executable() if not solo else None
        paths = list(dict.fromkeys(p for p in [path, fallback] if p))
        for path in paths:
            try:
                self.sf = chess.engine.SimpleEngine.popen_uci(path)
                self.sf.configure(
                    {
                        "Threads": threads,
                        "Hash": memory,
                        "Skill Level": 20,
                        "UCI_LimitStrength": False,
                        "Move Overhead": 25,
                    }
                )
                if self.tb and "SyzygyPath" in self.sf.options:
                    self.sf.configure({"SyzygyPath": self.table_path})
                self.sf.ping()
                break
            except (OSError, chess.engine.EngineError, TimeoutError) as exc:
                self.error = str(exc)
                if self.sf:
                    self.sf.close()
                self.sf = None

        self.panel = fusion.Panel(self.sf, threads, memory, self.table_path)

    def name(self):
        if not self.sf:
            return f"Hisn {VERSION} Solo"
        names = [self.sf.id["name"]]
        if self.panel.ready:
            names.extend(helper.id["name"] for helper in self.panel.helpers)
        return f"Hisn {VERSION} + " + " + ".join(names)

    def prepare_reply(self, board, seconds):
        """Prepare the predicted reply across the selected engines on the local board."""
        self.cancel_reply()
        if self.sf and not board.is_game_over(claim_draw=True):
            try:
                self.panel.route(seconds * 1000 >= self.fusion_min_ms)
                target = board.copy()
                if (
                    self.prediction
                    and self.prediction[0] == board.fen()
                    and self.prediction[1] in board.legal_moves
                ):
                    target.push(self.prediction[1])
                    if target.is_game_over(claim_draw=True):
                        return
                if self.panel.concurrent:
                    self.panel.start(target, self.game, min(seconds, 30), self.stop)
                self.background = self.sf.analysis(
                    target,
                    chess.engine.Limit(time=min(seconds, 30)),
                    game=self.game,
                    info=chess.engine.INFO_NONE,
                )
            except (chess.engine.EngineError, OSError, TimeoutError):
                self.background = None
                if self.panel.active:
                    self.panel.collect(())

    def cancel_reply(self):
        previous, self.background = self.background, None
        if self.panel.active:
            self.panel.collect(())
        if previous is not None:
            try:
                previous.stop()
                previous.wait()
            except (chess.engine.EngineError, OSError, TimeoutError):
                pass

    def finish(self):
        self.stop.set()
        self.panel.stop()
        active = self.analysis
        if active:
            try:
                active.stop()
            except chess.engine.EngineError:
                pass
        if self.worker:
            self.worker.join()
            self.worker = None

    def close(self):
        self.cancel_reply()
        self.finish()
        self.panel.close()
        if self.tb:
            self.tb.close()
        if self.sf:
            self.sf.close()

    def choose(self, board, limit, roots, emit):
        start = monotonic()
        self.prediction = None
        self.cancel_reply()
        limit = copy.copy(limit)
        moves = list(board.legal_moves) if roots is None else roots
        if not moves or board.is_game_over():
            return None
        budget = clock(limit, board.turn)
        if limit is not None:
            if (
                len(moves) == 1
                and roots is None
                and limit.time is None
                and (limit.white_clock is not None or limit.black_clock is not None)
                and not (limit.nodes or limit.depth or limit.mate)
            ):
                emit("info string Hisn only legal reply")
                return moves[0]
            exact = endings.solve(board, moves)
            if exact:
                move, distance = exact
                score = (
                    "cp 0"
                    if not distance
                    else f"mate {(distance + 1) // 2 if distance > 0 else distance // 2}"
                )
                emit("info string Hisn exact endgame")
                emit(f"info score {score} tbhits 1 pv {move.uci()}")
                return move
            # A proven immediate win takes precedence even in a very short game.
            if budget < 0.3 and not (limit.nodes or limit.mate or limit.depth):
                mate = mate_now(board, moves)
                if mate:
                    emit("info string Hisn forced mate")
                    emit(f"info depth 1 score mate 1 pv {mate.uci()}")
                    return mate
            if self.use_book:
                entry = repertoire.lookup(board, limit, budget, moves, solo=not self.sf)
                if entry:
                    move, record = entry
                    source = (
                        "lineage"
                        if "versions" in record
                        else "review"
                        if "played" in record
                        else "opening book"
                    )
                    emit(f"info string Hisn {source} depth {record['depth']}")
                    emit(f"info score cp {record['cp']} pv {move.uci()}")
                    return move
            solved = tables.candidates(self.tb, board, moves)
            if solved:
                moves, wdl = solved
                roots = moves
                emit(f"info string Hisn Syzygy WDL {wdl}")
                if len(moves) == 1 or (
                    wdl == 2 and budget <= 1.0 and not (limit.depth or limit.nodes or limit.mate)
                ):
                    emit(f"info tbhits 1 pv {moves[0].uci()}")
                    return moves[0]
                if (
                    wdl == 0
                    and budget <= 0.15
                    and (limit.white_clock is not None or limit.black_clock is not None)
                    and not (limit.nodes or limit.depth or limit.mate)
                ):
                    # Under pressure, bank time with a verified draw. Prefer a
                    # capture to reduce material when it preserves the result.
                    moves.sort(key=board.is_capture, reverse=True)
                    emit(f"info tbhits 1 pv {moves[0].uci()}")
                    return moves[0]
            # Spend no speculative proof time on very fast backend searches.
            if (
                not limit.nodes
                and budget >= (0.3 if self.sf else 0.08)
                and (not self.sf or limit.time is not None or limit.depth or limit.mate)
            ):
                seconds = min(0.025, 0.025 * budget)
                proof = Search(self.stop, seconds)
                line = proof.solve(board, moves, min(5, limit.depth or 5), quiet=True)
                if line:
                    emit("info string Hisn forced mate")
                    emit(
                        f"info depth {len(line)} score mate {(len(line) + 1) // 2} "
                        f"nodes {proof.nodes} pv " + " ".join(m.uci() for m in line)
                    )
                    return line[0]
        if self.sf and not self.stop.is_set():
            use_panel = self.panel.route(
                fusion.eligible(limit, roots, len(moves), self.fusion_min_ms)
            )
            if limit is not None:
                elapsed = monotonic() - start
                if limit.time is not None:
                    limit.time = max(0.001, limit.time - elapsed)
                field = "white_clock" if board.turn else "black_clock"
                if getattr(limit, field) is not None:
                    setattr(limit, field, max(0.001, getattr(limit, field) - elapsed))
            try:
                if self.panel.ready and not use_panel and limit and limit.time is not None:
                    emit(f"info string Hisn full threads {self.panel.threads}")
                if use_panel:
                    best = fusion.search(
                        self, board, moves, limit, clock(limit, board.turn), emit, info_line
                    )
                else:
                    rapid = (
                        limit is not None
                        and limit.time is None
                        and (limit.white_clock is not None or limit.black_clock is not None)
                        and not (limit.nodes or limit.depth or limit.mate)
                        and clock(limit, board.turn) < 0.5
                    )
                    flags = (
                        chess.engine.INFO_BASIC | chess.engine.INFO_SCORE
                        if rapid
                        else chess.engine.INFO_ALL
                    )
                    with self.sf.analysis(
                        compact_position(board) if rapid else board,
                        limit,
                        game=self.game,
                        root_moves=roots,
                        info=flags,
                    ) as active:
                        self.analysis = active
                        if self.stop.is_set():
                            active.stop()
                        fast = limit is not None and clock(limit, board.turn) < 0.5
                        if not fast:
                            for info in active:
                                if "depth" in info or "score" in info:
                                    emit(info_line(info, board.turn))
                        reply = active.wait()
                        best = reply.move
                        if not rapid and best in moves and reply.ponder:
                            after = board.copy(stack=False)
                            after.push(best)
                            self.prediction = (after.fen(), reply.ponder)
                        if fast:
                            last = active.info
                            if rapid and best in moves:
                                last["pv"] = [best]
                            emit(info_line(last, board.turn))
                if best in moves:
                    return best
            except (chess.engine.EngineError, TimeoutError, OSError) as exc:
                emit(f"info string Stockfish unavailable, switching to Solo: {exc}")
                self.sf.close()
                self.sf = None
            finally:
                self.analysis = None
        search = Search(
            self.stop, max(0, budget - (monotonic() - start)), limit.nodes if limit else None
        )
        depth = (limit.depth or (2 * limit.mate if limit.mate else 100)) if limit else 100
        return search.choose(board, moves, depth, emit)

    def run_search(self, board, limit, roots):
        try:
            move = self.choose(board, limit, roots, send)
        except (ValueError, RuntimeError, OSError, IndexError, KeyError) as exc:
            send(f"info string Search failed: {exc}")
            move = next(iter(board.legal_moves if roots is None else roots), None)
        if limit is None:
            self.stop.wait()
        send("bestmove " + (move.uci() if move else "0000"))

    def uci(self):
        for raw in sys.stdin:
            words = raw.strip().split()
            if not words:
                continue
            cmd, args = words[0], words[1:]
            try:
                if cmd == "uci":
                    send("id name " + self.name())
                    send("id author Hisn contributors")
                    if self.panel.others:
                        send("option name Fusion type check default true")
                        send("option name FusionMinMs type spin default 1000 min 250 max 60000")
                    send("option name OwnBook type check default true")
                    if self.sf:
                        send(
                            f"option name Threads type spin default {DEFAULT_THREADS} min 1 max 128"
                        )
                        send("option name Hash type spin default 256 min 1 max 16384")
                        send("option name SyzygyPath type string default <empty>")
                        send("option name Move Overhead type spin default 25 min 0 max 5000")
                        send("option name Clear Hash type button")
                    else:
                        send("info string Solo is much weaker. Run install.py. " + self.error)
                    send("uciok")
                elif cmd == "isready":
                    if self.sf and not (self.worker and self.worker.is_alive()):
                        self.sf.ping()
                    send("readyok")
                elif cmd == "quit":
                    break
                elif cmd in ("position", "stop", "go", "ucinewgame", "setoption"):
                    self.finish()
                    if cmd == "ucinewgame":
                        self.game += 1
                        self.board = chess.Board()
                    elif cmd == "setoption":
                        split = args.index("value") if "value" in args else len(args)
                        key = " ".join(args[1:split])
                        if key.lower() == "fusionminms":
                            self.fusion_min_ms = max(250, min(60000, int(args[split + 1])))
                        elif key.lower() == "ownbook":
                            self.use_book = args[split + 1].lower() == "true"
                        elif self.sf and key.lower() in (
                            "fusion",
                            "threads",
                            "hash",
                            "syzygypath",
                            "move overhead",
                            "clear hash",
                        ):
                            self.panel.configure(key, " ".join(args[split + 1 :]) or None)
                    elif cmd == "position":
                        previous, self.board = self.board, None
                        self.board = advance(previous, args)
                    elif cmd == "go":
                        if self.board is None:
                            raise ValueError("Position rejected")
                        limit, roots = limits(args, self.board)
                        self.stop.clear()
                        self.worker = threading.Thread(
                            target=self.run_search, args=(self.board, limit, roots)
                        )
                        self.worker.start()
            except (ValueError, IndexError, chess.engine.EngineError) as exc:
                send(f"info string {exc}")
                if cmd == "go":
                    send("bestmove 0000")


def send(line):
    print(line, flush=True)


def play(engine, args):
    board = position(["fen", *args.fen.split()])
    human = args.play == "white"
    print(engine.name())
    if not engine.sf:
        print("وضع Solo أضعف بكثير. شغّل install.py لتفعيل Stockfish.", engine.error)
    while True:
        if args.play:
            print(board.unicode(borders=True, orientation=human))
        if board.is_game_over(claim_draw=True):
            print(board.result(claim_draw=True))
            break
        if args.play and board.turn == human:
            try:
                code = input("نقلتك (e4 أو e2e4، للخروج quit) > ").strip()
                if code == "quit":
                    break
                move = board.parse_san(code)
                if not move:
                    raise ValueError()
                board.push(move)
            except ValueError:
                print("نقلة غير قانونية")
            except EOFError:
                break
        else:
            move = engine.choose(
                board,
                chess.engine.Limit(time=args.seconds),
                None,
                (lambda _: None) if args.play else send,
            )
            print("Beatrice", board.san(move), move.uci())
            if not args.play:
                break
            board.push(move)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo", action="store_true", help="Disable Stockfish")
    parser.add_argument("--play", choices=["white", "black"], help="Your color")
    parser.add_argument("--fen", help="Analyze a FEN or set the initial position")
    parser.add_argument("--seconds", type=float, default=5)
    args = parser.parse_args()
    if not 0 < args.seconds <= 86400:
        parser.error("Expected 0 < seconds <= 86400")
    engine = Hisn(args.solo)
    try:
        if args.play or args.fen:
            args.fen = args.fen or chess.STARTING_FEN
            play(engine, args)
        else:
            engine.uci()
    finally:
        engine.close()
