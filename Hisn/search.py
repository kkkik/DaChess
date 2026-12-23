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


def evaluate(board):
    total = 0
    for side in chess.COLORS:
        score = 0
        for kind in chess.PIECE_TYPES:
            for sq in board.pieces(kind, side):
                file, rank = chess.square_file(sq), chess.square_rank(sq)
                center = 7 - abs(file - 3.5) - abs(rank - 3.5)
                advance = rank if side else 7 - rank
                score += VALUE[kind]
                if kind == chess.PAWN:
                    score += 6 * advance + 2 * center
                elif kind == chess.KING:
                    score += 5 * center if board.occupied.bit_count() < 10 else -6 * center
                else:
                    score += (7 if kind == chess.KNIGHT else 2) * center
                    score += 2 * (board.attacks_mask(sq) & ~board.occupied_co[side]).bit_count()
        if len(board.pieces(chess.BISHOP, side)) >= 2:
            score += 30
        total += score if side == board.turn else -score
    return int(total)


class Halt(Exception):
    pass


class Search:
    def __init__(self, stop, seconds, nodes=None):
        self.stop = stop
        self.deadline = monotonic() + seconds
        self.limit = nodes
        self.nodes = 0

    def tick(self):
        if (
            self.stop.is_set()
            or monotonic() >= self.deadline
            or (self.limit is not None and self.nodes >= self.limit)
        ):
            raise Halt
        self.nodes += 1

    def prove(self, board, moves, plies):
        """Only checking attacks. Every legal defense must be answered."""
        self.tick()
        for move in moves:
            if not board.gives_check(move):
                continue
            board.push(move)
            try:
                replies = list(board.legal_moves)
                if not replies:
                    return [move]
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

    def solve(self, board, moves, max_plies=5):
        try:
            for depth in range(1, max_plies + 1, 2):
                line = self.prove(board, moves, depth)
                if line:
                    return line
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
        best, line = -MATE, []
        if depth <= 0:
            if depth <= -6:
                return evaluate(board), []
            if not checked:
                best = evaluate(board)
                alpha = max(alpha, best)
                if alpha >= beta:
                    return best, []
                moves = [m for m in moves if m.promotion or board.is_capture(m)]
        if roots is None:
            moves.sort(key=lambda m: priority(board, m), reverse=True)
        for move in moves:
            board.push(move)
            try:
                child, pv = self.negamax(board, depth - 1, -beta, -alpha, ply + 1)
            finally:
                board.pop()
            if -child > best:
                best, line = -child, [move, *pv]
            alpha = max(alpha, best)
            if alpha >= beta:
                break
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
