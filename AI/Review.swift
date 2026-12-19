import Foundation

enum Grade: String, CaseIterable, Codable {
    case brilliant, strong, good, bad

    func label(_ l: Language) -> String {
        switch self {
        case .brilliant: return l("Brilliant", "مدهشة")
        case .strong: return l("Strong", "قوية")
        case .good: return l("Good", "جيدة")
        case .bad: return l("Bad", "سيئة")
        }
    }

    var mark: String {
        switch self {
        case .brilliant: return "!!"
        case .strong: return "!"
        case .good: return "✓"
        case .bad: return "?"
        }
    }
}

struct Comparison {
    let best: Move
    let score: Int
    let playedScore: Int
    let depth: Int

    var loss: Int { max(0, score - playedScore) }

    func grade(sacrifice: Bool) -> Grade {
        if loss >= 100 { return .bad }
        if loss > 20 { return .good }
        if sacrifice && depth >= 3 && playedScore >= -30 && loss <= 10 { return .brilliant }
        return .strong
    }
}

struct TurnReview: Identifiable {
    let id: Int
    let before: Position
    let played: Move
    let notation: String
    let comparison: Comparison
    var grade: Grade
    let suggestion: String
    // Let the coach consider positional context around borderline thresholds,
    // but never manufacture a brilliant move or excuse a large tactical loss.
    var allowed: [Grade] {
        if grade == .brilliant { return [.brilliant, .strong] }
        switch comparison.loss {
        case 11...30: return [.strong, .good]
        case 80...125: return [.good, .bad]
        default: return [grade]
        }
    }

    var whiteScore: Int { comparison.playedScore * before.turn.step }

    func board(best: Bool) -> Position {
        var position = before
        position.advance(best ? comparison.best : played)
        return position
    }

    func localExplanation(_ l: Language) -> String {
        if comparison.playedScore >= 500_000 {
            return l("The engine found a forced mate in this line.", "وجد المحرك كش مات إجباريًا في هذا المسار.")
        }
        if comparison.score >= 500_000 {
            return l("The alternative forces mate.", "النقلة البديلة تؤدي إلى كش مات إجباري.")
        }
        if comparison.playedScore <= -500_000 {
            return l("The opponent can force mate.", "يستطيع الخصم فرض كش مات.")
        }
        if grade == .brilliant {
            return l("A higher-value piece is offered, but the search still favors the move.",
                     "عرّضت قطعة أعلى قيمة للأخذ، ومع ذلك بقيت النقلة ضمن أفضل الخيارات.")
        }
        if comparison.best == played {
            return l("The engine found no better move at this depth.", "لم يجد المحرك نقلة أفضل عند هذا العمق.")
        }
        let gap = String(format: "%.2f", Double(comparison.loss) / 100)
        return l("The alternative improves the evaluation by about \(gap) pawns.",
                 "البديل يحسّن التقييم بما يقارب \(gap) من قيمة بيدق.")
    }
}

enum Reviewer {
    enum Failure: Error { case missingHistory }

    // Old saves only have notation. Recover it by matching legal moves without
    // guessing a move when a record is ambiguous.
    static func analyze(_ match: Match, budget: Int = 180,
                        progress: @Sendable (Int) async -> Void = { _ in }) async throws -> [TurnReview] {
        let final = match.position
        var p = Position(id: final.id, rules: final.rules, kind: final.kind)
        var rows: [TurnReview] = []
        for (i, entry) in match.records.enumerated() {
            try Task.checkCancellation()
            p.ghosts = entry.illusions ?? []
            let legal = p.legal()
            let move: Move
            if let recorded = entry.move, legal.contains(recorded) {
                move = recorded
            } else {
                let matching = legal.filter { candidate in
                    var test = p
                    return test.advance(candidate).notation == entry.notation
                }
                guard matching.count == 1 else { throw Failure.missingHistory }
                move = matching[0]
            }
            let search = Search(bot: Bot.roster[0], elo: 2600, budget: budget)
            guard let score = search.compare(p, played: move, legal: legal) else { throw CancellationError() }
            var alternative = p
            let best = alternative.advance(score.best).notation
            let before = p
            p.advance(move)
            let value = before.board[move.from]?.kind.value ?? 0
            let offered = value >= 300 && value < Kind.king.value && move.fusion == nil &&
                value - (before.captured(by: move)?.kind.value ?? 0) >= 150 &&
                p.legal().contains { reply in
                    reply.to == move.to && p.captured(by: reply) != nil &&
                    (p.board[reply.from]?.kind.value ?? 0) + 120 < value
                }
            rows.append(TurnReview(id: i, before: before, played: move, notation: entry.notation,
                                   comparison: score, grade: score.grade(sacrifice: offered), suggestion: best))
            await progress(i + 1)
        }
        guard p.board == final.board && p.visits == final.visits else { throw Failure.missingHistory }
        return rows
    }
}
