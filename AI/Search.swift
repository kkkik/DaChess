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
        var best = fallback
        var roots = ordered(moves, model)
        for level in 1...depth {
            var scores: [(Move, Int)] = []
            var alpha = -1_000_000
            for move in roots {
                if stopped { break }
                var child = model
                child.advance(move)
                let style = model.board[move.from]?.kind == bot.focus ? 15 : 0
                let bias = Int.random(in: -noise...noise) + style
                let score = bias - negamax(child, level - 1, -1_000_000, bias - alpha)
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

    private func negamax(_ p: Position, _ depth: Int, _ lower: Int, _ upper: Int) -> Int {
        if stopped || p.quiet >= 100 { return 0 }
        if p.unseenKing == nil && p.insufficient { return 0 }
        if depth == 0 {
            if p.inCheck(p.turn) && p.legal().isEmpty { return -500_000 }
            return evaluate(p)
        }
        let moves = p.legal()
        if moves.isEmpty {
            if p.unseenKing == p.turn { return evaluate(p) }
            return p.inCheck(p.turn) ? -500_000 - depth : 0
        }
        var alpha = lower
        for move in ordered(moves, p) {
            var child = p
            child.advance(move)
            alpha = max(alpha, -negamax(child, depth - 1, -upper, -alpha))
            if alpha >= upper || stopped { break }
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
