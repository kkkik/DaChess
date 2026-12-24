"""Concurrent UCI searches with a bounded root challenge on disagreement."""

import os
from collections import Counter
from time import monotonic

import chess.engine

import partners
import repertoire

FAILURES = (chess.engine.EngineError, OSError, TimeoutError, ValueError)


def split(total, count=3):
    if count < 1 or total < count:
        raise ValueError("Insufficient resources")
    side = max(1, total // (2 * count))
    return (total - (count - 1) * side,) + (side,) * (count - 1)


def eligible(limit, roots, count, min_ms=250):
    """Avoid giving away search threads on tournament clocks or short requests."""
    return bool(
        limit
        and limit.time is not None
        and limit.time * 1000 >= min_ms
        and limit.white_clock is None
        and limit.black_clock is None
        and not (limit.depth or limit.nodes or limit.mate)
        and roots is None
        and count > 1
    )


class Panel:
    def __init__(self, anchor, threads, memory, directory):
        self.anchor = anchor
        self.threads = threads
        self.memory = memory
        self.enabled = True
        self.concurrent = False
        self.others = []
        self.active = []
        self.error = ""
        self.directory = directory
        if not anchor or os.environ.get("HISN_CLOCK_ONLY") == "1":
            return
        paths = [partners.executable(key) for key in ("plentychess", "reckless")]
        if not all(path.is_file() for path in paths):
            return
        try:
            for path in paths:
                helper = chess.engine.SimpleEngine.popen_uci(str(path), timeout=8)
                self.others.append(helper)
                self.options(helper)
            for key in ("viridithas", "stormphrax"):
                path = partners.executable(key)
                if not path.is_file():
                    continue
                extra = None
                try:
                    extra = chess.engine.SimpleEngine.popen_uci(str(path), timeout=8)
                    self.options(extra)
                    self.others.append(extra)
                except FAILURES as exc:
                    if extra:
                        extra.close()
                    self.error = str(exc)
            self.allocate()
        except FAILURES as exc:
            self.disable(exc)

    @property
    def helpers(self):
        return self.others[: max(0, min(self.threads, self.memory) - 1)]

    def options(self, engine):
        values = {}
        if self.directory and "SyzygyPath" in engine.options:
            values["SyzygyPath"] = str(self.directory)
        if "MoveOverhead" in engine.options:
            values["MoveOverhead"] = 15
        engine.configure(values)
        engine.ping()

    @property
    def ready(self):
        return self.enabled and len(self.helpers) >= 2

    def route(self, want_panel):
        policy = bool(want_panel and self.ready)
        if self.concurrent != policy:
            self.concurrent = policy
            self.allocate()
        return policy

    def allocate(self):
        self.concurrent = self.concurrent and self.ready
        for helper in self.others[len(self.helpers) if self.concurrent else 0 :]:
            helper.configure({"Hash": 1, "Threads": 1})
        group = [self.anchor, *self.helpers] if self.concurrent else [self.anchor]
        threads = split(self.threads, len(group)) if self.concurrent else [self.threads]
        memory = split(self.memory, len(group)) if self.concurrent else [self.memory]
        for engine, t, size in zip(group, threads, memory):
            if size < 1 or t < 1:
                raise ValueError("Invalid resource settings")
            engine.configure({"Threads": t, "Hash": size})
            engine.ping()

    def configure(self, key, value):
        lower = key.lower()
        if lower in ("hash", "threads", "fusion"):
            if lower == "fusion":
                self.enabled = value.lower() == "true"
            elif lower == "threads":
                self.threads = max(1, min(128, int(value)))
            else:
                self.memory = max(1, min(16384, int(value)))
            self.allocate()
        else:
            self.anchor.configure({key: value})
            if lower in ("clear hash", "syzygypath"):
                for helper in self.others:
                    if key in helper.options:
                        helper.configure({key: value})

    def stop(self):
        for active in self.active.copy():
            try:
                active.stop()
            except FAILURES:
                pass

    def close(self):
        self.stop()
        for helper in self.others:
            helper.close()
        self.others.clear()

    def disable(self, reason):
        self.error = str(reason)
        self.close()
        if self.anchor:
            self.allocate()

    def start(self, board, game, seconds, stop):
        self.active = []
        try:
            for engine in self.helpers:
                active = engine.analysis(
                    board,
                    chess.engine.Limit(time=seconds),
                    game=game,
                    info=chess.engine.INFO_BASIC | chess.engine.INFO_SCORE,
                )
                self.active.append(active)
                if stop.is_set():
                    active.stop()
        except FAILURES as exc:
            self.disable(exc)
            self.active = []

    def collect(self, moves):
        votes = []
        self.stop()
        try:
            for active in self.active:
                move = active.wait().move
                if move in moves:
                    votes.append(move)
        except FAILURES as exc:
            self.disable(exc)
        finally:
            self.active = []
        return votes


def challenge(votes, primary, score, history=None):
    """An old move must have live support and cannot break current agreement."""
    if len(votes) < 2:
        return None
    # Never overrule a reported forced win with a majority vote.
    if score is not None and score.is_mate() and score.mate() > 0:
        return None
    support = Counter(votes)
    best, n = support.most_common(1)[0]
    if best != primary and n > len(votes) // 2:
        return best
    if primary in support:
        return None
    if history in support and support[history] == n:
        return history
    return None


def search(owner, board, moves, limit, budget, emit, encode):
    """Use a single wall-clock budget. All helper searches end before verification."""
    panel = owner.panel
    start = monotonic()
    deadline = start + limit.time
    prior = repertoire.advisor(board, moves) if owner.use_book else None
    panel.start(board, owner.game, budget * 0.62, owner.stop)
    votes = None
    candidate = None
    last = None
    try:
        limit.time = max(0.001, deadline - monotonic())
        with owner.sf.analysis(board, limit, game=owner.game) as active:
            owner.analysis = active
            if owner.stop.is_set():
                active.stop()
            for info in active:
                if "depth" in info or "score" in info:
                    emit(encode(info, board.turn))
                # Keep the original search running through agreement. Interrupt
                # only when the alternative passes the live support check.
                if (
                    votes is None
                    and monotonic() - start >= budget * 0.65
                    and info.get("pv")
                    and not info.get("upperbound")
                    and not info.get("lowerbound")
                ):
                    votes = panel.collect(moves)
                    last = info["pv"][0]
                    score = info.get("score")
                    candidate = challenge(
                        votes, last, score.pov(board.turn) if score else None, prior
                    )
                    if candidate and deadline - monotonic() >= 0.035:
                        active.stop()
            answer = active.wait()
            primary = answer.move
            predicted = answer.ponder
            score = active.info.get("score")
    finally:
        if votes is None:
            votes = panel.collect(moves)
    if owner.stop.is_set() or primary not in moves:
        return primary
    if len(votes) < 2 or len(votes) != len(panel.helpers):
        emit("info string Hisn unavailable helpers, using main search")
        return primary
    rival = challenge(votes, primary, score.pov(board.turn) if score else None, prior)
    choice = primary
    decision = "agreement" if primary in votes else "anchor"
    left = deadline - monotonic() - 0.004
    if rival and left >= 0.025:
        with owner.sf.analysis(
            board, chess.engine.Limit(time=left), game=owner.game, root_moves=[primary, rival]
        ) as review:
            owner.analysis = review
            if owner.stop.is_set():
                review.stop()
            for info in review:
                if "depth" in info or "score" in info:
                    emit(encode(info, board.turn))
            reviewed = review.wait()
            checked = reviewed.move
            if checked in (primary, rival):
                choice = checked
                decision = "verified"
                predicted = reviewed.ponder
    if predicted:
        after = board.copy(stack=False)
        after.push(choice)
        owner.prediction = (after.fen(), predicted)
    emit(
        f"info string Hisn fusion {primary.uci()} "
        + " ".join(m.uci() for m in votes)
        + f" {decision} {choice.uci()}"
    )
    return choice
