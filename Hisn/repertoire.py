"""Position-keyed opening and review moves for fast play only."""

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def entries():
    combined = {}
    for filename in (
        "repertoire.json",
        "trio.json",
        "continuations.json",
        "lineage.json",
        "consensus.json",
        "branches.json",
        "lessons.json",
        "defense.json",
        "review.json",
    ):
        try:
            data = json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))
            if isinstance(data["entries"], dict):
                combined.update(data["entries"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return combined


def advisor(board, moves):
    """A verified historic candidate for long searches. It never decides a vote alone."""
    if board.is_repetition(2) or board.halfmove_clock >= 75:
        return None
    item = entries().get(board.epd(), {})
    if not item.get("verified") or "versions" not in item:
        return None
    try:
        proposed = board.parse_uci(item["pv"][0])
    except (KeyError, ValueError, IndexError, TypeError):
        return None
    return proposed if proposed in moves else None


def lookup(board, limit, budget, moves, solo=False):
    if (
        limit is None
        or limit.nodes
        or limit.depth
        or limit.mate
        or board.halfmove_clock >= 75
        or board.is_repetition(2)
        or (not solo and budget > 1.0)
        or board.occupied.bit_count() <= 5
    ):
        return None
    item = entries().get(board.epd())
    if not item:
        return None
    try:
        move = board.parse_uci(item["pv"][0])
        if (
            move not in moves
            or item["nodes"] < 1000000
            or item["depth"] < 16
            or type(item["cp"]) is not int
        ):
            return None
        board.push(move)
        try:
            if board.is_repetition(2):
                return None
        finally:
            board.pop()
        return move, item
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        return None
