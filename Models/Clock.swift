import Foundation

struct Tempo: Hashable, Codable {
    var seconds = 0
    var increment = 0
    var valid: Bool {
        (1...10859).contains(seconds) && (0...60).contains(increment) || self == Tempo()
    }
    var label: String {
        if seconds == 0 { return "∞" }
        let base = String(format: "%d:%02d", seconds / 60, seconds % 60)
        return increment > 0 ? base + " +\(increment)" : base
    }
    static let presets = [10, 30, 60, 180, 300, 600, 900, 1800, 0].map { Tempo(seconds: $0) }
}

struct DuelClock: Codable, Equatable {
    let tempo: Tempo
    private(set) var white: Double
    private(set) var black: Double
    private(set) var active: Side?
    private var since: Date

    init?(_ tempo: Tempo, now: Date = Date()) {
        guard tempo.valid, tempo.seconds > 0 else { return nil }
        self.tempo = tempo
        white = Double(tempo.seconds)
        black = white
        active = .white
        since = now
    }

    func left(_ side: Side, at now: Date = Date()) -> Double {
        let bank = side == .white ? white : black
        return max(0, bank - (active == side ? max(0, now.timeIntervalSince(since)) : 0))
    }

    func expired(at now: Date = Date()) -> Side? {
        if left(.white, at: now) == 0 { return .white }
        if left(.black, at: now) == 0 { return .black }
        return nil
    }

    mutating func freeze(at now: Date = Date()) {
        white = left(.white, at: now)
        black = left(.black, at: now)
        active = nil
    }

    mutating func start(_ side: Side, at now: Date = Date()) {
        active = side
        since = now
    }

    mutating func complete(_ side: Side, at now: Date) {
        freeze(at: now)
        if side == .white { white += Double(tempo.increment) }
        else { black += Double(tempo.increment) }
        start(side.other, at: now)
    }

    // A network snapshot carries remaining time instead of a device-specific clock origin.
    func snapshot(at now: Date = Date()) -> DuelClock {
        var copy = self
        copy.freeze(at: now)
        return copy
    }

    static func format(_ seconds: Double) -> String {
        let ticks = max(0, Int(ceil(min(999999, seconds) * 10)))
        if ticks < 100 { return String(format: "0:%02d.%d", ticks / 10, ticks % 10) }
        let s = (ticks + 9) / 10
        return String(format: "%d:%02d", s / 60, s % 60)
    }
}
