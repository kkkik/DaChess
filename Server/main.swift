import Foundation

// One serial arbiter owns all state. No accounts, chat or persistent identifiers.
final class Room {
    var game = Match(position: Position(id: Int.random(in: Start.range)), practice: false, bot: false)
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
var waiting: Guest?

func remove(_ guest: Guest) {
    if waiting === guest { waiting = nil }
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
        player = Guest(name)
        guests[player.token] = player
        if let peer = waiting {
            waiting = nil
            let room = Room()
            peer.room = room
            player.room = room
            player.opponent = peer.name
            peer.opponent = player.name
            player.side = Bool.random() ? .white : .black
            peer.side = player.side.other
        } else { waiting = player }
    }
    player.seen = now
    if request.leave == true {
        remove(player)
        return WireReply(ended: true)
    }
    guard let room = player.room else { return WireReply(token: player.token) }
    guard (0...room.moves.count).contains(request.ply) else { return WireReply(error: "sequence") }
    // Repeated submissions after a lost reply are idempotent.
    if let move = request.move, request.ply == room.moves.count, !room.closed {
        guard room.game.position.turn == player.side, room.game.play(move) else {
            return WireReply(error: "illegal")
        }
        room.moves.append(move)
        room.finished = room.game.result(room.game.position.legal()) != .playing
    }
    return WireReply(token: player.token, opponent: player.opponent, side: player.side,
                     start: room.game.position.id, moves: Array(room.moves.dropFirst(request.ply)),
                     ended: room.closed)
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
