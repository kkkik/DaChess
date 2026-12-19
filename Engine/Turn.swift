import Foundation

extension Position {
    var ghostReady: Bool { rules.ghosts && !placed && (ply / 2 + 1).isMultiple(of: 4) }

    func ghostOptions(using moves: [Move]) -> [Ghost] {
        guard ghostReady else { return [] }
        let occupied = Set(ghosts.map(\.square))
        var options: [Ghost] = []
        for move in moves {
            guard let piece = board[move.from], piece.kind != .king, board[move.to] == nil,
                  !occupied.contains(move.to), move.enPassant == nil, move.promotion == nil,
                  visits[move.to] < 2 else { continue }
            let ghost = Ghost(side: turn, kind: piece.kind, square: move.to)
            if !options.contains(ghost) { options.append(ghost) }
        }
        return options
    }

    @discardableResult
    mutating func place(_ ghost: Ghost) -> Bool {
        guard ghostReady, ghostOptions(using: legal()).contains(ghost) else { return false }
        ghosts.append(ghost)
        placed = true
        return true
    }

    @discardableResult
    mutating func probe(from: Int, to: Int) -> Bool {
        guard board.indices.contains(from), board[from]?.side == turn,
              control(from).contains(to),
              let index = ghosts.firstIndex(where: { $0.side != turn && $0.square == to })
        else { return false }
        ghosts.remove(at: index)
        return true
    }

    // Caller supplies a generated legal move. Only the moving side's clocks tick.
    @discardableResult
    mutating func advance(_ move: Move) -> Record {
        let player = turn, mover = board[move.from]!, victim = captured(by: move)
        let partner = move.fusion == nil ? nil : board[move.to]?.kind
        var notation = mover.kind.rawValue + coordinate(move.from)
        notation += move.fusion != nil ? "+" : (victim == nil ? "–" : "×")
        notation += coordinate(move.to)
        if let kind = move.promotion ?? move.fusion { notation += "=" + kind.rawValue }
        if move.castleRook != nil { notation = move.to % 8 == 6 ? "O-O" : "O-O-O" }
        if move.enPassant != nil { notation += " e.p." }
        let oldLoss = loss
        passing = nil
        loss = nil
        for s in board.indices where board[s]?.side == player {
            var p = board[s]!
            p.tired = false
            if p.refusing {
                p.refusing = false
                p.loyalty = 30
            }
            p.leapWait = max(0, p.leapWait - 1)
            board[s] = p
        }
        relocate(move)
        let fell = !open(move.to)
        if fell { notation += " ⊗" }
        if mover.kind == .pawn && abs(move.from - move.to) == 16 && !fell {
            passing = (move.from + move.to) / 2
        }
        if mover.kind == .empress && abs(move.from % 8 - move.to % 8) *
            abs(move.from / 8 - move.to / 8) == 2 {
            board[move.to]?.leapWait = 2
        }
        if rules.rebels {
            if victim?.kind == .pawn && !fell {
                loss = Loss(side: player.other, square: move.enPassant ?? move.to, attacker: mover.id)
            }
            morale(mover: mover, victim: victim, oldLoss: oldLoss, move: move)
        }
        if rules.ghosts {
            ghosts = ghosts.filter { ghost in
                let s = ghost.square
                return open(s) && board[s] == nil && (ghost.side == player || !attacked(s, by: player))
            }
        }
        placed = false
        quiet = mover.kind == .pawn || victim != nil || partner != nil || fell ? 0 : quiet + 1
        ply += 1
        turn = player.other
        if inCheck(turn) { notation += "+" }
        return Record(side: player, notation: notation, captured: victim?.kind, consumed: partner,
                      collapsed: fell ? move.fusion ?? move.promotion ?? mover.kind : nil)
    }

    private mutating func morale(mover: Piece, victim: Piece?, oldLoss: Loss?, move: Move) {
        let repeated = mover.kind == .queen && lastQueen[turn.rawValue] == mover.id
        lastQueen[turn.rawValue] = mover.kind == .queen ? mover.id : nil
        for s in board.indices where board[s]?.side == turn {
            var piece = board[s]!
            let defended = attacked(s, by: turn)
            var delta = defended ? 5 : (attacked(s, by: turn.other) ? -15 : 0)
            if repeated && piece.id != mover.id { delta -= 12 }
            if let lost = oldLoss, lost.side == turn, lost.attacker != victim?.id,
               distance(lost.square, s) <= 1 { delta -= 10 }
            if victim != nil && (s == move.to || control(s).contains(move.to)) {
                delta = max(delta, min(10, delta + 10))
            }
            piece.loyalty = min(100, max(0, piece.loyalty + delta))
            piece.refusing = piece.loyalty == 0
            board[s] = piece
        }
    }

    // Canonical repetition key omits irrelevant identities, move counts and clocks.
    func key(legal moves: [Move]) -> String {
        var key = "\(turn.rawValue)"
        if let ep = passing, moves.contains(where: { $0.enPassant != nil }) { key += "e\(ep)" }
        for side in Side.allCases {
            if let k = king(side), board[k]?.moved == false {
                for r in board.indices where board[r]?.side == side && board[r]?.kind == .rook && board[r]?.moved == false {
                    key += "r\(r)"
                }
            }
        }
        for s in board.indices {
            key += "|"
            if rules.entropy { key += "\(visits[s])" }
            guard let p = board[s] else { continue }
            key += p.side == .white ? p.kind.rawValue : p.kind.rawValue.lowercased()
            if !p.moved && p.kind == .pawn { key += "*" }
            if p.tired { key += "t" }
            if p.leapWait > 0 { key += "l\(p.leapWait)" }
            if rules.rebels {
                key += "m\(p.loyalty)"
                if lastQueen[p.side.rawValue] == p.id { key += "q" }
                if loss?.attacker == p.id { key += "a" }
            }
        }
        if let loss { key += "s\(loss.square)" }
        if rules.ghosts {
            key += "g\(ply % 8)"
            for g in ghosts.sorted(by: { $0.square < $1.square }) {
                key += "\(g.side.rawValue)\(g.kind.rawValue)\(g.square)"
            }
        }
        return key
    }

    var insufficient: Bool {
        let material = board.indices.filter { board[$0] != nil && board[$0]?.kind != .king }
        if material.isEmpty { return true }
        guard !rules.entropy && !rules.rebels && !rules.cooldown else { return false }
        if material.count == 1, let kind = board[material[0]]?.kind {
            return kind == .knight || kind == .bishop
        }
        return material.allSatisfy { board[$0]?.kind == .bishop }
            && Set(material.map { ($0 / 8 + $0 % 8) % 2 }).count == 1
    }
}
