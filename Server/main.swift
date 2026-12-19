import Foundation

// One serial arbiter owns all state. No accounts, chat or persistent identifiers.
struct Queue: Hashable {
    let tempo: Tempo
    let variant: GameKind
}

final class Room {
    var game: Match
    init(queue: Queue) {
        game = Match(position: Position(id: Int.random(in: Start.range), kind: queue.variant),
                     practice: false, bot: false, tempo: queue.tempo)
    }
    var moves: [Move] = []
    var closed = false
    var finished = false
}

final class Guest {
    let name: String
    let token = UUID().uuidString
    var seen = Date()
    var room: Room?
    var opponent: String?
    var side: Side = .white

    init(_ name: String) { self.name = name }
}

var guests = [String: Guest]()
var waiting: [Queue: Guest] = [:]

func remove(_ guest: Guest) {
    waiting = waiting.filter { $0.value !== guest }
    if guest.room?.finished == false { guest.room?.closed = true }
    guests[guest.token] = nil
}

func handle(_ request: WireRequest) -> WireReply {
    let now = Date()
    for g in Array(guests.values) where now.timeIntervalSince(g.seen) > 60 { remove(g) }
    let player: Guest
    if let token = request.token {
        guard let guest = guests[token] else { return WireReply(error: "expired") }
        player = guest
    } else {
        guard let name = request.name, Alias.valid(name), guests.count < 512,
              request.move == nil, request.ply == 0 else { return WireReply(error: "invalid") }
        let tempo = request.tempo ?? Tempo()
        guard tempo.valid else { return WireReply(error: "clock") }
        let queue = Queue(tempo: tempo, variant: request.variant ?? .catalog)
        player = Guest(name)
        guests[player.token] = player
        if let peer = waiting.removeValue(forKey: queue) {
            let room = Room(queue: queue)
            peer.room = room
            player.room = room
            player.opponent = peer.name
            peer.opponent = player.name
            player.side = Bool.random() ? .white : .black
            peer.side = player.side.other
        } else { waiting[queue] = player }
    }
    player.seen = now
    if request.leave == true {
        remove(player)
        return WireReply(ended: true)
    }
    guard let room = player.room else { return WireReply(token: player.token) }
    guard (0...room.moves.count).contains(request.ply) else { return WireReply(error: "sequence") }
    if !room.finished && !room.closed && room.game.clock?.expired(at: now) != nil {
        room.game.pauseClock(at: now)
        room.finished = true
    }
    if request.resign == true && !room.finished && !room.closed {
        room.finished = room.game.resign(player.side, at: now)
    }
    // Repeated submissions after a lost reply are idempotent.
    if let move = request.move, request.ply == room.moves.count, !room.closed, !room.finished {
        guard room.game.position.turn == player.side, room.game.play(move, at: now) else {
            return WireReply(error: "illegal")
        }
        room.moves.append(move)
        room.finished = room.game.result(room.game.position.legal()) != .playing
    }
    return WireReply(token: player.token, opponent: player.opponent, side: player.side,
                     start: room.game.position.id, moves: Array(room.moves.dropFirst(request.ply)),
                     ended: room.closed, clock: room.game.clock?.snapshot(),
                     variant: room.game.position.kind, resigned: room.game.resigned)
}

while let line = readLine() {
    autoreleasepoolIfAvailable {
        let request = try? JSONDecoder().decode(WireRequest.self, from: Data(line.utf8))
        let response = request.map(handle) ?? WireReply(error: "malformed")
        let output = try! JSONEncoder().encode(response)
        FileHandle.standardOutput.write(output + Data([10]))
    }
}

func autoreleasepoolIfAvailable(_ body: () -> Void) {
    #if canImport(ObjectiveC)
    autoreleasepool(invoking: body)
    #else
    body()
    #endif
}
