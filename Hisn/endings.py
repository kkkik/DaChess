"""Generate exact KQ vs K and KR vs K distance-to-mate tables locally."""

from collections import deque
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import chess

ROOT = Path(__file__).resolve().parent
SIZE = 64**3 * 2
BITS, KINGS = chess.BB_SQUARES, chess.BB_KING_ATTACKS
NAMES = {chess.QUEEN: "kqk", chess.ROOK: "krk"}


CHECKSUMS = {
    chess.QUEEN: "d315dcda30260084381f54ba9fccca9bbd6a4b60c2bfb845a9ac4c9a8b584f1c",
    chess.ROOK: "da5f663796d3e712d82500f2efb697947008b50f3ebad8534df4e619374d9274",
}


def index(king, slider, bare, defending):
    return (king << 13) | (slider << 7) | (bare << 1) | defending


def rays(piece, sq, occupancy):
    moves = chess.BB_RANK_ATTACKS[sq][chess.BB_RANK_MASKS[sq] & occupancy]
    moves |= chess.BB_FILE_ATTACKS[sq][chess.BB_FILE_MASKS[sq] & occupancy]
    if piece == chess.QUEEN:
        moves |= chess.BB_DIAG_ATTACKS[sq][chess.BB_DIAG_MASKS[sq] & occupancy]
    return moves


def generate(piece):
    # Zero denotes a draw or an illegal position. Wins store plies + 1.
    values = bytearray(SIZE)
    pending = bytearray(SIZE)
    queue = deque()
    for king in range(64):
        safe = chess.BB_ALL & ~(BITS[king] | KINGS[king])
        for slider in range(64):
            if king == slider:
                continue
            attacks = rays(piece, slider, BITS[king])
            for bare in chess.scan_forward(safe & ~BITS[slider]):
                pos = index(king, slider, bare, True)
                # A legal capture of the slider counts as a permanent draw exit.
                pending[pos] = (KINGS[bare] & safe & ~attacks).bit_count()
                if not pending[pos] and attacks & BITS[bare]:
                    values[pos] = 1
                    queue.append(pos)

    while queue:
        pos = queue.popleft()
        king, slider, bare = pos >> 13, (pos >> 7) & 63, (pos >> 1) & 63
        if pos & 1:
            # The stronger side needs just one winning successor. BFS finds
            # the fastest first. Its predecessor may not already give check.
            for old in chess.scan_forward(KINGS[king] & ~KINGS[bare] & ~BITS[slider]):
                prev = index(old, slider, bare, False)
                if not values[prev] and not rays(piece, slider, BITS[old]) & BITS[bare]:
                    values[prev] = values[pos] + 1
                    queue.append(prev)
            blockers = BITS[king] | BITS[bare]
            for old in chess.scan_forward(rays(piece, slider, blockers) & ~blockers):
                prev = index(king, old, bare, False)
                if not values[prev] and not rays(piece, old, BITS[king]) & BITS[bare]:
                    values[prev] = values[pos] + 1
                    queue.append(prev)
        else:
            # A defender loses only after every exit is proved losing.
            for old in chess.scan_forward(KINGS[bare] & ~KINGS[king] & ~BITS[slider]):
                prev = index(king, slider, old, True)
                pending[prev] -= 1
                if not pending[prev]:
                    values[prev] = values[pos] + 1
                    queue.append(prev)
    return values


@lru_cache(maxsize=2)
def load(piece):
    try:
        data = (ROOT / (NAMES[piece] + ".dtm")).read_bytes()
    except OSError:
        return None
    return data if sha256(data).hexdigest() == CHECKSUMS[piece] else None


def solve(board, moves):
    """Return (move, signed plies) or None if history or clock may matter."""
    if board.occupied.bit_count() != 3 or board.castling_rights:
        return None
    sliders = board.rooks | board.queens
    if not sliders or board.is_repetition(2):
        return None
    slider = chess.lsb(sliders)
    strong = board.color_at(slider)
    data = load(board.piece_type_at(slider))
    if not data:
        return None
    attacking = board.turn == strong
    choices = []
    for move in moves:
        board.push(move)
        try:
            if board.is_repetition(3):
                return None
            if board.occupied.bit_count() == 2:
                value = 0
            else:
                value = data[
                    index(
                        board.king(strong),
                        chess.lsb(board.queens | board.rooks),
                        board.king(not strong),
                        board.turn != strong,
                    )
                ]
            if value and board.halfmove_clock + value - 1 > 100:
                return None
            # For the side with material, prefer the minimum DTM over a draw.
            # For the bare king, prefer a draw, otherwise prolong the game.
            choices.append((value if value else 1000, move))
        finally:
            board.pop()
    if not choices:
        return None
    distance, move = (min if attacking else max)(choices, key=lambda pair: pair[0])
    board.push(move)
    try:
        if board.is_repetition(2):
            return None
    finally:
        board.pop()
    return move, (0 if distance == 1000 else distance if attacking else -distance)


if __name__ == "__main__":
    for piece, name in NAMES.items():
        table = generate(piece)
        if sha256(table).hexdigest() != CHECKSUMS[piece]:
            raise RuntimeError(f"Invalid generated table for {name}")
        path = ROOT / (name + ".dtm")
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(table)
        tmp.replace(path)
        print(name, "wins", SIZE - table.count(0), "max plies", max(table) - 1)
