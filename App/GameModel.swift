import Foundation
#if canImport(UIKit)
import UIKit
import Observation
#endif

enum Mode: Int, CaseIterable { case bot, local, online }
enum StartMode: Int, CaseIterable { case standard, intelligence, random, daily, number }

struct SavedGame: Codable {
    var match: Match
    var bot: Bot
    var strength: Int
    var delta: Int?
}

struct LocalData: Codable {
    var rating = Rating()
    var game: SavedGame?
}

#if canImport(UIKit)
@Observable
#endif
@MainActor
final class GameModel {
    var tempo = Tempo()
    var remoteClock: DuelClock?
    var clock: DuelClock? { mode == .online ? remoteClock : match?.clock }
    var rotated = false
    var boardSide: Side {
        let fixed = mode == .local && clock != nil && !privateBoard
        let bottom: Side = fixed ? .white : viewer
        return rotated ? bottom.other : bottom
    }
    private var privateBoard: Bool {
        guard let rules = match?.position.rules else { return false }
        return rules.fog || rules.ghosts
    }
    var handoff: Bool { mode == .local && (clock == nil || privateBoard) }
    var avatar = min(15, max(0, UserDefaults.standard.object(forKey: "avatar") as? Int ?? 14)) {
        didSet { UserDefaults.standard.set(avatar, forKey: "avatar") }
    }
    var mode = Mode.bot
    var startMode = StartMode.standard
    var variant: GameKind {
        switch startMode {
        case .standard: return .standard
        case .intelligence: return .intelligence
        default: return .catalog
        }
    }
    func choose(_ kind: GameKind) {
        switch kind {
        case .standard: startMode = .standard; rules = Rules()
        case .catalog: startMode = .random; rules = Rules()
        case .intelligence: startMode = .intelligence; rules = Rules(fusion: true)
        }
    }

    var wantsResignation = false
    var sound = UserDefaults.standard.object(forKey: "sounds") as? Bool ?? true {
        didSet { UserDefaults.standard.set(sound, forKey: "sounds") }
    }
    var number = "518"
    var rules = Rules()
    var practice = true
    var bot = Bot.roster[1]
    var strength = 1200
    var name = UserDefaults.standard.string(forKey: "alias") ?? ""
    var server = UserDefaults.standard.string(forKey: "server")
        ?? (Bundle.main.object(forInfoDictionaryKey: "DachessServer") as? String ?? "")
    var arabic = UserDefaults.standard.object(forKey: "arabic") as? Bool
        ?? (Locale.preferredLanguages.first?.hasPrefix("ar") == true)
    var lang: Language { Language(arabic) }
    var theme = UserDefaults.standard.data(forKey: "palette").flatMap(Palette.read) ?? Palette.presets[0]
    var local = LocalData()
    var match: Match?
    var legal: [Move] = []
    var result = ResultState.playing
    var selected: Int?
    var promotions: [Move] = []
    var ghostMode = false
    var pass = false
    var dissolved: [Int] = []
    var last: Move?
    var shake = 0
    var busy = false
    var delta: Int?
    var waiting = false
    var disconnected = false
    var problem: String?
    var opponent = ""
    var mySide = Side.white
    private var token: String?
    private var pending: Move?
    private var worker: Task<Void, Never>?

    init() {
        if let data = UserDefaults.standard.data(forKey: "local.v1"),
           let state = try? JSONDecoder().decode(LocalData.self, from: data) {
            local = state
        }
        #if DEBUG && targetEnvironment(simulator)
        if let scene = ProcessInfo.processInfo.environment["DACHESS_PREVIEW"] {
            preview(scene)
        }
        #endif
    }

    #if DEBUG && targetEnvironment(simulator)
    private func preview(_ scene: String) {
        local = LocalData()
        name = "Nova"
        arabic = scene.hasSuffix("-ar")
        bot = Bot.roster.last!
        strength = bot.elo
        tempo = Tempo(seconds: 300)
        if scene.hasPrefix("intelligence") {
            choose(.intelligence)
            match = Match(position: Position(id: 518, kind: .intelligence), practice: false, bot: true)
            refresh()
            select(11)
        } else if scene.hasPrefix("review") || scene.hasPrefix("mate") {
            var demo = Match(position: Position(id: 518, kind: .standard), practice: false, bot: true)
            for (a,b) in [(12,28),(52,36),(5,26),(57,42),(3,39),(62,45),(39,53)] {
                let move = Move(from: a, to: b)
                if demo.play(move) { last = move }
            }
            match = demo
            refresh()
        } else if scene.hasPrefix("board") {
            var demo = Match(position: Position(id: 518), practice: false, bot: true, tempo: tempo)
            for (a,b) in [(12,28), (52,36), (6,21), (57,42), (5,33), (48,40), (33,42), (51,42)] {
                let move = Move(from: a, to: b)
                if demo.play(move) { last = move }
            }
            match = demo
            refresh()
        }
    }
    #endif

    var id: Int? {
        guard let value = Int(number), Start.range.contains(value) else { return nil }
        return value
    }

    var ready: Bool {
        guard tempo.valid, Alias.valid(name), mode != .bot || (200...2600).contains(strength) else { return false }
        if mode == .online { return OnlineClient.endpoint(server) != nil }
        return startMode != .number || id != nil
    }

    var viewer: Side { mode == .local ? (match?.position.turn ?? .white) : mySide }
    var interactive: Bool {
        !busy && !pass && !disconnected && result == .playing && match?.position.turn == viewer
    }

    func setLanguage() {
        arabic.toggle()
        UserDefaults.standard.set(arabic, forKey: "arabic")
    }

    func setTheme(_ value: Palette) {
        guard value.valid else { return }
        theme = value
        UserDefaults.standard.set(try? JSONEncoder().encode(theme), forKey: "palette")
    }

    func begin() {
        guard ready else { return }
        UserDefaults.standard.set(name, forKey: "alias")
        resetUI()
        if mode == .online {
            UserDefaults.standard.set(server, forKey: "server")
            connect()
            return
        }
        let start: Int
        switch startMode {
        case .standard, .intelligence: start = 518
        case .random: start = Int.random(in: Start.range)
        case .daily: start = Start.daily()
        case .number: start = id!
        }
        match = Match(position: Position(id: start, rules: rules, kind: variant),
                      practice: mode == .local && practice, bot: mode == .bot, tempo: tempo)
        refresh()
        save()
    }

    func resume() {
        guard let saved = local.game else { return }
        resetUI()
        match = saved.match
        mode = saved.match.bot ? .bot : .local
        setOpening(saved.match.position)
        bot = Bot.roster.first { $0.name == saved.bot.name } ?? Bot.roster[0]
        strength = saved.strength
        delta = saved.delta
        rules = saved.match.position.rules
        practice = saved.match.practice
        tempo = match?.clock?.tempo ?? Tempo()
        pass = handoff
        refresh()
        if result != .playing { pass = false; save() }
        think()
    }

    private func save() {
        guard let match, mode != .online else { return }
        if mode == .bot && result != .playing && delta == nil {
            let before = local.rating.elo
            var score = 0.5
            switch result {
            case .mate(let winner), .timeout(let winner), .resigned(let winner): score = winner == .white ? 1 : 0
            default: break
            }
            local.rating.update(against: strength, score: score)
            delta = local.rating.elo - before
        }
        local.game = SavedGame(match: match, bot: bot, strength: strength, delta: delta)
        UserDefaults.standard.set(try? JSONEncoder().encode(local), forKey: "local.v1")
    }

    func reveal() {
        pass = false
        match?.resumeClock()
        save()
    }

    func checkTime() {
        guard mode != .online, result == .playing, let loser = clock?.expired() else { return }
        worker?.cancel()
        busy = false
        pass = false
        promotions = []
        selected = nil
        ghostMode = false
        match?.pauseClock()
        result = .timeout(loser.other)
        save()
        feedback()
    }

    private func setOpening(_ p: Position) {
        startMode = p.kind == .catalog ? .number : (p.kind == .standard ? .standard : .intelligence)
        number = String(p.id)
    }

    func resign() {
        checkTime()
        guard let position = match?.position, result == .playing, !disconnected, !wantsResignation else { return }
        if mode == .online {
            pending = nil
            wantsResignation = true
            busy = true
            return
        }
        worker?.cancel()
        guard match?.resign(mode == .bot ? mySide : position.turn) == true else { checkTime(); return }
        resetUI()
        refresh()
        save()
        feedback()
    }

    func rematch() {
        guard let p = match?.position, mode != .online else { return }
        home()
        setOpening(p)
        begin()
    }

    func home() {
        worker?.cancel()
        worker = nil
        if let token, let url = OnlineClient.endpoint(server) {
            Task { _ = try? await OnlineClient(url: url).send(WireRequest(token: token, leave: true)) }
        }
        match = nil
        resetUI()
    }

    private func resetUI() {
        wantsResignation = false
        rotated = false
        remoteClock = nil
        pass = false
        busy = false
        waiting = false
        disconnected = false
        mySide = .white
        token = nil
        pending = nil
        selected = nil
        ghostMode = false
        promotions = []
        last = nil
        dissolved = []
        delta = nil
        result = .playing
    }

    private func refresh() {
        guard let match else { return }
        legal = match.position.legal()
        result = match.result(legal)
    }

    func undo() {
        guard mode == .local, match?.canUndo == true else { return }
        match?.undo()
        resetUI()
        refresh()
        save()
    }

    var targets: [Move] {
        guard let selected, let p = match?.position else { return [] }
        let moves = legal.filter { $0.from == selected }
        if !ghostMode { return moves }
        let squares = Set(p.ghostOptions(using: moves).map(\.square))
        return moves.filter { squares.contains($0.to) }
    }

    func select(_ square: Int) {
        guard interactive, let p = match?.position, let piece = p.board[square],
              piece.side == viewer else { return }
        selected = square
        if piece.refusing { shake += 1 }
    }

    func tap(_ square: Int) {
        checkTime()
        guard interactive, let p = match?.position else { return }
        let actions = targets.filter { $0.accepts(square) }
        if let from = selected, let piece = p.board[from] {
            if ghostMode, !actions.isEmpty {
                if match?.place(Ghost(side: viewer, kind: piece.kind, square: square)) == true {
                    ghostMode = false
                    selected = nil
                    save()
                    feedback()
                }
                return
            }
            if !ghostMode, match?.probe(from: from, to: square) == true {
                dissolved = [square]
                selected = nil
                save()
                feedback()
                return
            }
            if actions.count > 1 { promotions = actions; return }
            if let move = actions.first { submit(move); return }
        }
        if selected == square || p.board[square]?.side != viewer { selected = nil }
        else { select(square) }
    }

    func submit(_ move: Move) {
        checkTime()
        guard interactive, legal.contains(move) else { return }
        selected = nil
        promotions = []
        if mode == .online {
            pending = move
            busy = true
        } else {
            apply(move)
            think()
        }
    }

    @discardableResult
    private func apply(_ move: Move) -> Bool {
        guard let prior = match?.position, match?.play(move) == true else { return false }
        let remaining = match!.position.ghosts
        dissolved = prior.ghosts.filter { !remaining.contains($0) }.map(\.square)
        ghostMode = false
        last = move
        refresh()
        pass = handoff && result == .playing
        if pass { match?.pauseClock() }
        save()
        feedback()
        #if canImport(UIKit)
        if sound, let current = match?.position {
            Sounds.shared.play(.forMove(move, capture: prior.captured(by: move) != nil,
                                       check: current.inCheck(current.turn), result: result))
        }
        #endif
        return true
    }

    private func feedback() {
        #if canImport(UIKit)
        UIImpactFeedbackGenerator(style: .soft).impactOccurred()
        #endif
    }

    private func think() {
        guard mode == .bot, result == .playing, let position = match?.position,
              position.turn == .black else { return }
        busy = true
        let engine = bot, elo = strength
        let budget = max(35, min(2000, Int((clock?.left(.black) ?? 300) * 22)))
        let delay = min(320, budget / 3)
        worker = Task {
            let work = Task.detached(priority: .userInitiated) {
                Search(bot: engine, elo: elo, budget: budget).choose(position)
            }
            let choice = await withTaskCancellationHandler(operation: { await work.value },
                                                           onCancel: { work.cancel() })
            try? await Task.sleep(for: .milliseconds(delay))
            guard !Task.isCancelled, let choice else { return }
            checkTime()
            guard result == .playing else { return }
            if let ghost = choice.ghost { _ = match?.place(ghost) }
            busy = false
            apply(choice.move)
        }
    }

    private func connect() {
        guard let url = OnlineClient.endpoint(server) else { return }
        waiting = true
        let client = OnlineClient(url: url)
        worker = Task {
            var failures = 0
            while !Task.isCancelled {
                let request = WireRequest(name: token == nil ? name : nil, token: token,
                                          ply: match?.position.ply ?? 0, move: pending, tempo: tempo,
                                          variant: variant, resign: wantsResignation)
                do {
                    let reply = try await client.send(request)
                    if Task.isCancelled { return }
                    guard let key = reply.token, UUID(uuidString: key) != nil else {
                        throw URLError(.cannotParseResponse)
                    }
                    token = key
                    if reply.ended {
                        waiting = false
                        disconnected = true
                        busy = false
                        problem = lang("Opponent left the game.", "غادر المنافس المباراة.")
                        return
                    }
                    if let start = reply.start, match == nil {
                        guard Start.range.contains(start), let side = reply.side, let other = reply.opponent
                        else { throw URLError(.badServerResponse) }
                        guard (reply.variant ?? .catalog) == variant, variant == .catalog || start == 518 else {
                            throw URLError(.unsupportedURL)
                        }
                        mySide = side
                        opponent = other
                        match = Match(position: Position(id: start, kind: variant), practice: false, bot: false)
                        waiting = false
                        refresh()
                    }
                    for move in reply.moves {
                        guard apply(move) else { throw URLError(.badServerResponse) }
                    }
                    if let position = match?.position, tempo.seconds > 0 {
                        guard var snapshot = reply.clock, snapshot.tempo == tempo,
                              snapshot.white.isFinite, snapshot.black.isFinite,
                              (0...999999).contains(snapshot.white), (0...999999).contains(snapshot.black)
                        else { throw URLError(.badServerResponse) }
                        if let loser = snapshot.expired() {
                            result = .timeout(loser.other)
                            promotions = []
                            selected = nil
                        } else if result == .playing { snapshot.start(position.turn) }
                        remoteClock = snapshot
                    }
                    if let loser = reply.resigned, result == .playing {
                        _ = match?.resign(loser)
                        refresh()
                        remoteClock?.freeze()
                    } else if request.resign == true && result == .playing {
                        throw URLError(.badServerResponse)
                    }
                    if request.move != nil { pending = nil; busy = wantsResignation }
                    if result != .playing {
                        wantsResignation = false
                        busy = false
                        promotions = []
                        selected = nil
                        return
                    }
                    failures = 0
                } catch {
                    if Task.isCancelled { return }
                    failures += 1
                    if failures >= 3 || token == nil {
                        home()
                        problem = lang("Connection lost. Check the match server.",
                                       "انقطع الاتصال. تحقّق من خادم اللعب.")
                        return
                    }
                }
                let steps = match == nil || tempo.seconds == 0 ? 19 : 5
                for _ in 0..<steps {
                    if Task.isCancelled || ((pending != nil || wantsResignation) && failures == 0) { break }
                    try? await Task.sleep(for: .milliseconds(50))
                }
            }
        }
    }
}
