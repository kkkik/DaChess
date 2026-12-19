import Foundation

struct Decision {
    let ghost: Ghost?
    let move: Move
}

struct Search {
    let bot: Bot
    let elo: Int
    private let deadline: ContinuousClock.Instant

    init(bot: Bot, elo: Int, budget: Int = 2000) {
        self.bot = bot
        self.elo = min(2600, max(200, elo))
        deadline = .now + .milliseconds(min(budget, 180 + self.elo / 2))
    }

    private var stopped: Bool { Task.isCancelled || ContinuousClock.now >= deadline }

    func choose(_ position: Position) -> Decision? {
        let moves = position.legal()
        guard let fallback = moves.randomElement() else { return nil }
        let side = position.turn
        let visible = position.visible(to: side)
        var model = position
        for s in model.board.indices where !visible.contains(s) {
            model.board[s] = nil
            model.visits[s] = 0
        }
        if model.king(side.other) == nil { model.unseenKing = side.other }
        for g in position.ghosts where g.side != side && visible.contains(g.square) {
            model.board[g.square] = Piece(id: 64 + g.square, kind: g.kind, side: g.side)
        }
        model.ghosts = []
        let ghost = position.ghostOptions(using: moves).max { a, b in
            a.kind.value + center(a.square) < b.kind.value + center(b.square)
        }
        if Int.random(in: 0..<1800) < 940 - elo {
            return Decision(ghost: ghost, move: fallback)
        }
        let depth = elo < 750 ? 1 : elo < 1450 ? 2 : elo < 2100 ? 3 : 4
        let noise = max(0, 2400 - elo) * max(0, 2400 - elo) / 16500
        var limit = Limit(deadline: deadline)
        var best = fallback
        var roots = ordered(moves, model)
        for level in 1...depth {
            var scores: [(Move, Int)] = []
            var alpha = -1_000_000
            for move in roots {
                if stopped { break }
                var child = model
                child.advance(move)
                let style = preference(move, in: model, after: child)
                let bias = Int.random(in: -noise...noise) + style
                let score = bias - negamax(child, level - 1, -1_000_000, bias - alpha, &limit)
                if stopped { break }
                scores.append((move, score))
                alpha = max(alpha, score)
            }
            if scores.count != roots.count { break }
            roots = scores.sorted { $0.1 > $1.1 }.map(\.0)
            best = roots[0]
        }
        return Decision(ghost: ghost?.square == best.to ? nil : ghost, move: best)
    }

    private func preference(_ move: Move, in p: Position, after next: Position) -> Int {
        let focus = p.board[move.from]?.kind == bot.focus ? 10 : 0
        switch bot.icon {
        case "BF": return focus + next.control(move.to).count * 2
        case "MC": return focus + center(move.to) * 2 + (next.attacked(move.to, by: p.turn) ? 8 : 0)
        case "GK": return focus + (next.inCheck(next.turn) ? 34 : 0) + (p.captured(by: move) == nil ? 0 : 14)
        default: return focus + (move.castleRook != nil ? 40 : 0) + (next.attacked(move.to, by: p.turn) ? 20 : 0)
        }
    }

    // Live opponents obey their clock. Review work depends only on the position.
    private struct Limit {
        var deadline: ContinuousClock.Instant?
        var nodes = Int.max
        var exhausted: Bool {
            Task.isCancelled || nodes < 0 || (deadline.map { ContinuousClock.now >= $0 } ?? false)
        }
    }

    private func negamax(_ p: Position, _ depth: Int, _ lower: Int, _ upper: Int, _ limit: inout Limit) -> Int {
        limit.nodes -= 1
        if limit.exhausted { return 0 }
        if p.quiet >= 100 && !p.inCheck(p.turn) { return 0 }
        if p.unseenKing == nil && p.insufficient { return 0 }
        if depth == 0 {
            if p.unseenKing == nil && p.legal(firstOnly: true).isEmpty {
                return p.inCheck(p.turn) ? -500_000 : 0
            }
            return p.quiet >= 100 ? 0 : evaluate(p)
        }
        let moves = p.legal()
        if moves.isEmpty {
            if p.unseenKing == p.turn { return evaluate(p) }
            return p.inCheck(p.turn) ? -500_000 - depth : 0
        }
        if p.quiet >= 100 { return 0 }
        var alpha = lower
        for move in ordered(moves, p) {
            var child = p
            child.advance(move)
            alpha = max(alpha, -negamax(child, depth - 1, -upper, -alpha, &limit))
            if alpha >= upper || limit.exhausted { break }
        }
        return alpha
    }

    private func ordered(_ moves: [Move], _ p: Position) -> [Move] {
        moves.sorted { priority($0, p) > priority($1, p) }
    }

    private func priority(_ m: Move, _ p: Position) -> Int {
        var score = p.captured(by: m)?.kind.value ?? 0
        score += m.promotion?.value ?? 0
        score += m.fusion == nil ? 0 : 80
        score -= p.visits[m.to] == 2 ? (p.board[m.from]?.kind.value ?? 0) : 0
        return score + center(m.to)
    }

    private func center(_ s: Int) -> Int {
        14 - abs(2 * (s % 8) - 7) - abs(2 * (s / 8) - 7)
    }

    private func evaluate(_ p: Position) -> Int {
        var balance = 0
        for s in p.board.indices {
            guard let piece = p.board[s] else { continue }
            var value = piece.kind.value
            value += piece.kind == .king ? -center(s) : center(s) * 2
            value += p.control(s).count * 3
            if piece.kind == .pawn { value += abs(s / 8 - piece.side.home) * 9 }
            if piece.fused { value += 16 }
            if piece.tired { value -= 15 }
            if piece.refusing { value -= 65 }
            value -= (100 - piece.loyalty) / 3
            if p.visits[s] == 2 { value -= 8 }
            balance += piece.side == p.turn ? value : -value
        }
        return balance - (p.inCheck(p.turn) ? 45 : 0)
    }
}

extension Search {
    // Always examine the opposing reply. Deeper iterations share a fixed node
    // allowance, and only a fully completed iteration may change the result.
    func compare(_ p: Position, played: Move, legal: [Move]) -> Comparison? {
        var alternatives = ordered(legal.filter { $0 != played }, p)
        var finished: Comparison?
        var limit = Limit()
        for depth in 2...5 {
            if depth == 3 { limit.nodes = p.rules.rebels ? 2400 : 6000 }
            var best = played
            var bestScore = -1_000_000
            var actual = 0
            for move in [played] + alternatives {
                var child = p
                child.advance(move)
                let value = -negamax(child, depth - 1, -1_000_000, -bestScore, &limit)
                if Task.isCancelled { return nil }
                if limit.exhausted { return finished }
                if move == played { actual = value }
                if value > bestScore { best = move; bestScore = value }
            }
            finished = Comparison(best: best, score: bestScore, playedScore: actual, depth: depth)
            if let i = alternatives.firstIndex(of: best) { alternatives.swapAt(0, i) }
            if actual >= 500_000 { break }
        }
        return finished
    }
}
