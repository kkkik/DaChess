"""Concurrent UCI searches with a bounded root challenge on disagreement."""

from time import monotonic

import chess.engine

import partners

FAILURES = (chess.engine.EngineError, OSError, TimeoutError, ValueError)


def split(total):
    side = max(1, total // 4)
    return total - 2 * side, side, side


class Panel:
    def __init__(self, anchor, threads, memory, directory):
        self.anchor = anchor
        self.threads = threads
        self.memory = memory
        self.enabled = True
        self.others = []
        self.active = []
        self.error = ""
        self.directory = directory
        if not anchor:
            return
        paths = [partners.executable(key) for key in ("plentychess", "reckless")]
        if not all(path.is_file() for path in paths):
            return
        try:
            for path in paths:
                helper = chess.engine.SimpleEngine.popen_uci(str(path), timeout=8)
                self.others.append(helper)
                self.options(helper)
            self.allocate()
        except FAILURES as exc:
            self.disable(exc)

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
        return self.enabled and len(self.others) == 2 and self.threads >= 3 and self.memory >= 3

    def allocate(self):
        group = [self.anchor, *self.others] if self.ready else [self.anchor]
        threads = split(self.threads) if self.ready else [self.threads]
        memory = split(self.memory) if self.ready else [self.memory]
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
            for engine in self.others:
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


def challenge(votes, primary, score):
    if len(votes) != 2 or votes[0] != votes[1] or votes[0] == primary:
        return None
    # Never overrule a reported forced win with a majority vote.
    if score is not None and score.is_mate() and score.mate() > 0:
        return None
    return votes[0]


def search(owner, board, moves, limit, budget, emit, encode):
    """Use a single wall-clock budget. All helper searches end before verification."""
    panel = owner.panel
    start = monotonic()
    fixed = limit.time is not None
    use = (
        panel.ready
        and budget >= 0.065
        and len(moves) > 1
        and not (limit.nodes or limit.mate or limit.depth)
    )
    deadline = start + (limit.time if fixed else budget)
    if use:
        panel.start(board, owner.game, max(0.01, budget * 0.92), owner.stop)
        if fixed:
            limit.time = max(0.001, budget * 0.76 - (monotonic() - start))

    def run(bound, allowed):
        with owner.sf.analysis(board, bound, game=owner.game, root_moves=allowed) as active:
            owner.analysis = active
            if owner.stop.is_set():
                active.stop()
            for info in active:
                if "depth" in info or "score" in info:
                    emit(encode(info, board.turn))
            best = active.wait().move
            score = active.info.get("score")
            return best, score.pov(board.turn) if score else None

    try:
        primary, score = run(limit, None if len(moves) == board.legal_moves.count() else moves)
    finally:
        votes = panel.collect(moves) if use else []
    if not use or owner.stop.is_set() or primary not in moves:
        return primary
    rival = challenge(votes, primary, score)
    choice = primary
    decision = "agreement" if primary in votes else "anchor"
    left = deadline - monotonic() - 0.003
    if rival and left >= 0.012:
        # Give the arbiter only the two actual proposals, never an unreviewed vote.
        candidate, _ = run(chess.engine.Limit(time=left), [primary, rival])
        if candidate in (primary, rival):
            choice = candidate
            decision = "verified"
    emit(
        f"info string Hisn fusion {primary.uci()} "
        + " ".join(m.uci() for m in votes)
        + f" {decision} {choice.uci()}"
    )
    return choice
