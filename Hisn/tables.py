"""Install basic Syzygy tables and probe up to five pieces."""

import hashlib
import io
import os
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import chess
import chess.syzygy

ROOT = Path(__file__).resolve().parent
DIRECTORY = ROOT / "bin" / "syzygy4"
URL = (
    "https://files.pythonhosted.org/packages/93/09/"
    "7d04d7581ae3bb8b598017941781bceb7959dd1b13e3ebf7b6a2cd843bc9/chess-1.11.2.tar.gz"
)
SHA256 = "a8b43e5678fdb3000695bdaa573117ad683761e5ca38e591c4826eba6d25bb39"
FILES = sorted(
    name + ext for name in chess.syzygy.tablenames(piece_count=4) for ext in (".rtbw", ".rtbz")
)


def install(data, directory=DIRECTORY):
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError("Table source checksum mismatch")
    directory.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for name in FILES:
                member = tar.getmember("chess-1.11.2/data/syzygy/regular/" + name)
                if not member.isfile():
                    raise ValueError("Invalid table file")
                with tar.extractfile(member) as source:
                    (Path(temp) / name).write_bytes(source.read())
        directory.mkdir(exist_ok=True)
        for name in FILES:
            os.replace(Path(temp) / name, directory / name)


def available(directory=DIRECTORY):
    return all((directory / name).is_file() for name in FILES)


def fetch():
    with urllib.request.urlopen(URL, timeout=60) as source:
        install(source.read(8_000_000))
    print(f"Installed {len(FILES)} Syzygy files in {DIRECTORY}")


def coverage(tb):
    if not tb:
        return 0
    for size in (5, 4, 3):
        if all(
            name in tb.wdl and name in tb.dtz for name in chess.syzygy.tablenames(piece_count=size)
        ):
            return size
    return 0


def candidates(tb, board, moves):
    """Filter by WDL and distance to the next conversion, from the mover's POV.

    Missing data or uncertain fifty-move margins leave the root untouched.
    For draws or losses keep equivalent choices available to the main search.
    """
    if (
        tb is None
        or board.occupied.bit_count() > 5
        or chess.syzygy.calc_key(board) not in tb.wdl
        or board.castling_rights
        or board.is_repetition(2)
        or board.halfmove_clock >= 90
    ):
        return None
    scored = []
    try:
        for move in moves:
            zero = board.is_zeroing(move)
            board.push(move)
            try:
                if board.is_checkmate():
                    return [move], 2
                if board.is_game_over() or board.is_repetition(3):
                    value, distance = 0, 0
                else:
                    value = -tb.probe_wdl(board)
                    # Cursed wins and blessed losses are draws under the 50-move rule.
                    if abs(value) == 1:
                        value = 0
                    distance = 1 if zero else abs(tb.probe_dtz(board)) + 1 if value else 0
                    if value and not zero and board.halfmove_clock + distance - 1 > 99:
                        return None
                scored.append((value, distance, move))
            finally:
                board.pop()
    except (KeyError, OSError):
        return None
    if not scored:
        return None
    best = max(item[0] for item in scored)
    pool = [(distance, move) for value, distance, move in scored if value == best]
    if best == 2:
        shortest = min(distance for distance, _ in pool)
        pool = [(d, m) for d, m in pool if d == shortest]
    return [m for _, m in pool], best


if __name__ == "__main__":
    fetch()
