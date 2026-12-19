import Foundation

struct Match: Codable {
    private(set) var position: Position
    private(set) var records: [Record] = []
    private var keys: [String]
    private var undoPoint: Position?
    private var turnStart: Position
    let practice: Bool
    let bot: Bool
    private(set) var clock: DuelClock?
    private var undoClock: DuelClock?
    private(set) var resigned: Side?

    @discardableResult
    mutating func resign(_ side: Side, at now: Date = Date()) -> Bool {
        guard result(position.legal(), at: now) == .playing else { return false }
        resigned = side
        pauseClock(at: now)
        undoPoint = nil
        return true
    }

    mutating func pauseClock(at now: Date = Date()) { clock?.freeze(at: now) }
    mutating func resumeClock(at now: Date = Date()) {
        if clock?.active == nil { clock?.start(position.turn, at: now) }
    }

    init(position: Position, practice: Bool, bot: Bool, tempo: Tempo = Tempo(), now: Date = Date()) {
        clock = DuelClock(tempo, now: now)
        self.position = position
        turnStart = position
        keys = [position.key(legal: position.legal())]
        self.practice = practice
        self.bot = bot
    }

    var canUndo: Bool { practice && !bot && undoPoint != nil }

    func result(_ moves: [Move], at now: Date = Date()) -> ResultState {
        if let side = resigned { return .resigned(side.other) }
        if let lost = clock?.expired(at: now) { return .timeout(lost.other) }
        if moves.isEmpty {
            return position.inCheck(position.turn) ? .mate(position.turn.other) : .stalemate
        }
        if position.insufficient { return .insufficient }
        if position.quiet >= 100 { return .fiftyMoves }
        if keys.filter({ $0 == keys.last }).count >= 3 { return .repetition }
        return .playing
    }

    @discardableResult
    mutating func play(_ move: Move, at now: Date = Date()) -> Bool {
        let moves = position.legal()
        guard result(moves, at: now) == .playing, moves.contains(move) else { return false }
        if practice && !bot {
            undoPoint = turnStart
            undoClock = clock
        }
        clock?.complete(position.turn, at: now)
        let illusions = position.ghosts
        var entry = position.advance(move)
        entry.move = move
        entry.illusions = illusions.isEmpty ? nil : illusions
        records.append(entry)
        let replies = position.legal()
        keys.append(position.key(legal: replies))
        if result(replies, at: now) != .playing { pauseClock(at: now) }
        turnStart = position
        return true
    }

    mutating func place(_ ghost: Ghost) -> Bool { position.place(ghost) }
    mutating func probe(from: Int, to: Int) -> Bool { position.probe(from: from, to: to) }

    mutating func undo(at now: Date = Date()) {
        guard canUndo, let previous = undoPoint else { return }
        position = previous
        clock = undoClock
        clock?.start(previous.turn, at: now)
        undoClock = nil
        turnStart = previous
        undoPoint = nil
        records.removeLast()
        keys.removeLast()
    }
}
