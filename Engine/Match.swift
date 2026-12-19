import Foundation

struct Match: Codable {
    private(set) var position: Position
    private(set) var records: [Record] = []
    private var keys: [String]
    private var undoPoint: Position?
    private var turnStart: Position
    let practice: Bool
    let bot: Bool

    init(position: Position, practice: Bool, bot: Bool) {
        self.position = position
        turnStart = position
        keys = [position.key(legal: position.legal())]
        self.practice = practice
        self.bot = bot
    }

    var canUndo: Bool { practice && !bot && undoPoint != nil }

    func result(_ moves: [Move]) -> ResultState {
        if moves.isEmpty {
            return position.inCheck(position.turn) ? .mate(position.turn.other) : .stalemate
        }
        if position.insufficient { return .insufficient }
        if position.quiet >= 100 { return .fiftyMoves }
        if keys.filter({ $0 == keys.last }).count >= 3 { return .repetition }
        return .playing
    }

    @discardableResult
    mutating func play(_ move: Move) -> Bool {
        let moves = position.legal()
        guard result(moves) == .playing, moves.contains(move) else { return false }
        if practice && !bot { undoPoint = turnStart }
        let entry = position.advance(move)
        records.append(entry)
        keys.append(position.key(legal: position.legal()))
        turnStart = position
        return true
    }

    mutating func place(_ ghost: Ghost) -> Bool { position.place(ghost) }
    mutating func probe(from: Int, to: Int) -> Bool { position.probe(from: from, to: to) }

    mutating func undo() {
        guard canUndo, let previous = undoPoint else { return }
        position = previous
        turnStart = previous
        undoPoint = nil
        records.removeLast()
        keys.removeLast()
    }
}
