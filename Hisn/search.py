"""Hisn's independent tactical solver and lightweight standalone player."""

from time import monotonic

import chess

MATE = 100_000
VALUE = [0, 100, 320, 335, 500, 940, 0]


def priority(board, move):
    victim = board.piece_type_at(move.to_square) or int(board.is_en_passant(move))
    return (
        VALUE[move.promotion or 0]
        + 10 * VALUE[victim]
        - VALUE[board.piece_type_at(move.from_square)] // 10
    )


# Piece-square terms share White's orientation. Precompute the passed pawn
# cones and king shields once, outside the search.
CENTER = [
    int(7 - abs(chess.square_file(sq) - 3.5) - abs(chess.square_rank(sq) - 3.5))
    for sq in chess.SQUARES
]
ADJACENT = [
    ((chess.BB_FILES[f - 1] if f else 0) | (chess.BB_FILES[f + 1] if f < 7 else 0))
    for f in range(8)
]
PASSED = {
    side: [
        sum(chess.BB_RANKS[r] for r in range(8) if (r > sq // 8 if side else r < sq // 8))
        & (ADJACENT[sq % 8] | chess.BB_FILES[sq % 8])
        for sq in chess.SQUARES
    ]
    for side in chess.COLORS
}


def evaluate(board):
    total = 0
    endgame = not board.queens and (board.rooks | board.knights | board.bishops).bit_count() <= 4
    for side in chess.COLORS:
        us = board.occupied_co[side]
        pawns = board.pawns & us
        enemy_pawns = board.pawns & ~us
        score = 0
        for kind in chess.PIECE_TYPES:
            for sq in chess.scan_forward(board.pieces_mask(kind, side)):
                file, rank = sq % 8, sq // 8
                center = CENTER[sq]
                advance = rank if side else 7 - rank
                score += VALUE[kind]
                if kind == chess.PAWN:
                    score += 4 * advance + 3 * center
                    if not pawns & ADJACENT[file]:
                        score -= 12
                    if (pawns & chess.BB_FILES[file]).bit_count() > 1:
                        score -= 9
                    if not enemy_pawns & PASSED[side][sq]:
                        score += (0, 5, 9, 16, 28, 55, 100, 0)[advance]
                elif kind == chess.KING:
                    if endgame:
                        score += 8 * center
                    else:
                        score -= 7 * center
                        score += 10 * (chess.BB_PAWN_ATTACKS[side][sq] & pawns).bit_count()
                        if advance == 0 and file in (1, 2, 6):
                            score += 22
                else:
                    if kind == chess.ROOK and not pawns & chess.BB_FILES[file]:
                        score += 10 if enemy_pawns & chess.BB_FILES[file] else 20
                    score += (7 if kind == chess.KNIGHT else 2) * center
                    score += 2 * (board.attacks_mask(sq) & ~us).bit_count()
        if (board.bishops & us).bit_count() >= 2:
            score += 30
        total += score if side == board.turn else -score
    return total


class Halt(Exception):
    pass


class Search:
    def __init__(self, stop, seconds, nodes=None):
        self.stop = stop
        self.deadline = monotonic() + seconds
        self.limit = nodes
        self.nodes = 0
        self.best_moves = {}
        self.killers = {}
        self.history = {}
        self.static = {}

    def static_score(self, board, key):
        value = self.static.get(key)
        if value is None:
            value = evaluate(board)
            if len(self.static) < 32768:
                self.static[key] = value
        return value

    def order(self, board, move, ply, preferred):
        if move == preferred:
            return 1000000
        if board.is_capture(move) or move.promotion:
            return 100000 + priority(board, move)
        if move == self.killers.get(ply):
            return 50000
        return self.history.get((board.turn, move), 0)

    def tick(self):
        if (
            self.stop.is_set()
            or monotonic() >= self.deadline
            or (self.limit is not None and self.nodes >= self.limit)
        ):
            raise Halt
        self.nodes += 1

    def prove(self, board, moves, plies, quiet=False):
        """A quiet first move may force mate in two. Require every legal defense."""
        self.tick()
        for move in moves:
            if board.gives_check(move) == quiet:
                continue
            board.push(move)
            try:
                replies = list(board.legal_moves)
                if not replies:
                    if board.is_check():
                        return [move]
                    continue
                if (
                    plies < 3
                    or board.can_claim_fifty_moves()
                    or (board.halfmove_clock >= 7 and board.can_claim_threefold_repetition())
                ):
                    continue
                longest = []
                for reply in replies:
                    board.push(reply)
                    try:
                        if board.is_seventyfive_moves() or board.is_fivefold_repetition():
                            line = None
                        else:
                            line = self.prove(board, board.legal_moves, plies - 2)
                    finally:
                        board.pop()
                    if not line:
                        break
                    if len(line) >= len(longest):
                        longest = [reply, *line]
                else:
                    return [move, *longest]
            finally:
                board.pop()
        return None

    def solve(self, board, moves, max_plies=5, quiet=False):
        try:
            for depth in range(1, max_plies + 1, 2):
                line = self.prove(board, moves, depth)
                if line:
                    return line
            if quiet and max_plies >= 3:
                return self.prove(board, moves, 3, quiet=True)
        except Halt:
            pass
        return None

    def negamax(self, board, depth, alpha, beta, ply, roots=None):
        self.tick()
        moves = roots if roots is not None else list(board.legal_moves)
        checked = board.is_check()
        if not moves:
            return (-MATE + ply if checked else 0), []
        if ply and (
            board.is_insufficient_material() or board.is_fifty_moves() or board.is_repetition(3)
        ):
            return 0, []
        # Cache static values and preferred moves, never history-dependent draw scores.
        key = board._transposition_key()
        best, line = -MATE, []
        if depth <= 0:
            if depth <= -6:
                return self.static_score(board, key), []
            if not checked:
                best = self.static_score(board, key)
                alpha = max(alpha, best)
                if alpha >= beta:
                    return best, []
                moves = [m for m in moves if m.promotion or board.is_capture(m)]
        if roots is None:
            preferred = self.best_moves.get(key)
            moves.sort(key=lambda m: self.order(board, m, ply, preferred), reverse=True)
        for index, move in enumerate(moves):
            board.push(move)
            try:
                # Principal variation search. Re-search any improving scout
                # inside the window so a bound is never treated as an exact score.
                if index and depth > 1 and alpha + 1 < beta:
                    child, pv = self.negamax(board, depth - 1, -alpha - 1, -alpha, ply + 1)
                    if alpha < -child < beta:
                        child, pv = self.negamax(board, depth - 1, -beta, -alpha, ply + 1)
                else:
                    child, pv = self.negamax(board, depth - 1, -beta, -alpha, ply + 1)
            finally:
                board.pop()
            if -child > best:
                best, line = -child, [move, *pv]
            alpha = max(alpha, best)
            if alpha >= beta:
                if depth > 0 and not (move.promotion or board.is_capture(move)):
                    self.killers[ply] = move
                    hkey = board.turn, move
                    self.history[hkey] = min(40000, self.history.get(hkey, 0) + depth * depth)
                break
        if line and depth > 0 and len(self.best_moves) < 32768:
            self.best_moves[key] = line[0]
        return best, line

    def choose(self, board, moves, depth, emit):
        ordered = sorted(moves, key=lambda m: priority(board, m), reverse=True)
        move = ordered[0]
        for d in range(1, depth + 1):
            try:
                score, pv = self.negamax(board, d, -MATE, MATE, 0, ordered)
            except Halt:
                break
            move = pv[0]
            ordered.remove(move)
            ordered.insert(0, move)
            mate = abs(score) > MATE - 1000
            distance = (MATE - abs(score) + 1) // 2
            result = f"mate {distance if score > 0 else -distance}" if mate else f"cp {score}"
            emit(
                f"info depth {d} score {result} nodes {self.nodes} pv "
                + " ".join(m.uci() for m in pv)
            )
            if mate:
                break
        return move
