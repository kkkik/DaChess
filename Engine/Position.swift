import Foundation

struct Position: Equatable, Codable {
    let id: Int
    let rules: Rules
    private var variant: GameKind?
    var kind: GameKind { variant ?? .catalog }
    var board: [Piece?]
    var visits = [Int](repeating: 0, count: 64)
    var turn = Side.white
    var ply = 0
    var quiet = 0
    var passing: Int?
    var loss: Loss?
    var lastQueen = [Int?](repeating: nil, count: 2)
    var ghosts: [Ghost] = []
    var placed = false
    var unseenKing: Side? // Search only, for a masked fog position.

    init(id: Int, rules: Rules = Rules(), kind: GameKind = .catalog) {
        self.id = kind == .catalog ? id : 518
        variant = kind
        var enabled = rules
        if kind == .intelligence { enabled.fusion = true }
        self.rules = enabled
        board = Start.board(kind == .catalog ? id : 518)
        if kind == .intelligence {
            for side in Side.allCases {
                for file in 0..<8 {
                    let square = (side.home + 2 * side.step) * 8 + file
                    board[square] = Piece(id: square, kind: .pawn, side: side, moved: true)
                }
                for file in [1, 6] { board[side.home * 8 + file]?.kind = .chancellor }
            }
        }
    }

    func open(_ s: Int) -> Bool { visits[s] < 3 }

    func king(_ side: Side) -> Int? {
        board.firstIndex { $0?.kind == .king && $0?.side == side }
    }

    func inCheck(_ side: Side) -> Bool {
        guard let k = king(side) else { return unseenKing != side }
        return attacked(k, by: side.other)
    }

    private static let straight = [(1,0), (-1,0), (0,1), (0,-1)]
    private static let diagonal = [(1,1), (1,-1), (-1,1), (-1,-1)]
    private static let all = straight + diagonal
    private static let leaps = [(2,1), (2,-1), (-2,1), (-2,-1), (1,2), (-1,2), (1,-2), (-1,-2)]

    // Control includes defended friendly pieces, pinned pieces and fatigued guards.
    func control(_ s: Int) -> [Int] {
        guard let piece = board[s] else { return [] }
        var result: [Int] = []
        func trace(_ vectors: [(Int, Int)], sliding: Bool = false) {
            for (dx, dy) in vectors {
                var cursor = s
                while let next = offset(cursor, dx, dy), open(next) {
                    result.append(next)
                    if !sliding || board[next] != nil { break }
                    cursor = next
                }
            }
        }
        switch piece.kind {
        case .pawn, .vanguard:
            trace([(1, piece.side.step), (-1, piece.side.step)])
            if piece.kind == .vanguard { trace(Self.leaps) }
        case .knight: trace(Self.leaps)
        case .king: trace(Self.all)
        case .bishop, .archbishop:
            trace(Self.diagonal, sliding: true)
            if piece.kind == .archbishop { trace(Self.leaps) }
        case .rook, .chancellor:
            trace(Self.straight, sliding: true)
            if piece.kind == .chancellor { trace(Self.leaps) }
        case .queen, .empress:
            trace(Self.all, sliding: true)
            if piece.kind == .empress && piece.leapWait == 0 { trace(Self.leaps) }
        }
        return result
    }

    func attacked(_ s: Int, by side: Side) -> Bool {
        board.indices.contains { board[$0]?.side == side && control($0).contains(s) }
    }

    func visible(to side: Side) -> Set<Int> {
        guard rules.fog else { return Set(board.indices) }
        var seen = Set<Int>()
        for s in board.indices where board[s]?.side == side {
            seen.insert(s)
            seen.formUnion(control(s))
            if board[s]?.kind == .king {
                for (x,y) in Self.all {
                    if let next = offset(s, x, y) { seen.insert(next) }
                }
            }
        }
        if turn == side { seen.formUnion(legal().map(\.to)) }
        return seen
    }

    private func castles(_ s: Int) -> [Move] {
        guard board[s]?.moved == false, s / 8 == turn.home, !inCheck(turn) else { return [] }
        let base = 8 * turn.home
        var result: [Move] = []
        func path(_ a: Int, _ b: Int) -> ClosedRange<Int> { min(a,b)...max(a,b) }
        for r in base..<(base + 8) {
            guard let rook = board[r], rook.side == turn, rook.kind == .rook,
                  !rook.moved, !rook.refusing else { continue }
            let move = Move(from: s, to: base + (r > s ? 6 : 2), castleRook: r)
            let route = Set(path(s, move.to)).union(path(r, move.rookEnd))
            guard route.allSatisfy({ open($0) && ($0 == s || $0 == r || board[$0] == nil) }),
                  visits[move.rookEnd] < 2 else { continue }
            var transit = self
            transit.board[s] = nil
            if path(s, move.to).allSatisfy({ !transit.attacked($0, by: turn.other) }) {
                result.append(move)
            }
        }
        return result
    }

    private func candidates(_ s: Int, _ piece: Piece) -> [Move] {
        var result: [Move] = []
        let foot = piece.kind == .pawn || piece.kind == .vanguard
        func add(_ dest: Int, forward: Bool = false) {
            var move = Move(from: s, to: dest)
            if let target = board[dest] {
                if target.side == turn {
                    guard rules.fusion, !target.refusing else { return }
                    var product = piece.kind.fused(with: target.kind)
                    if kind == .intelligence {
                        let pair: Set<Kind> = [piece.kind, target.kind]
                        if pair == [.pawn] {
                            result.append(Move(from: s, to: dest, fusion: .knight))
                        } else if pair == [.pawn, .bishop] { product = .rook }
                        else if pair == [.pawn, .rook] { product = .queen }
                    }
                    guard let product else { return }
                    move.fusion = product
                } else if forward || target.kind == .king { return }
            } else if foot && !forward && distance(s, dest) == 1 {
                guard piece.kind == .pawn, dest == passing,
                      let victim = offset(dest, 0, -turn.step),
                      board[victim]?.side == turn.other, board[victim]?.kind == .pawn else { return }
                move.enPassant = victim
            }
            if piece.kind == .pawn && dest / 8 == turn.other.home && move.fusion == nil {
                for kind in Kind.promotions {
                    move.promotion = kind
                    result.append(move)
                }
            } else { result.append(move) }
        }
        for d in control(s) { add(d) }
        if foot, let next = offset(s, 0, turn.step), open(next) {
            add(next, forward: true)
            if piece.kind == .pawn, !piece.moved, s / 8 == turn.home + turn.step,
               board[next] == nil, let far = offset(next, 0, turn.step),
               open(far), board[far] == nil { add(far, forward: true) }
        }
        if piece.kind == .king { result += castles(s) }
        return result
    }

    func legal(firstOnly: Bool = false) -> [Move] {
        var ready: [Move] = [], tired: [Move] = []
        for s in board.indices {
            guard let piece = board[s], piece.side == turn, !piece.refusing else { continue }
            for move in candidates(s, piece) {
                var next = self
                next.relocate(move)
                guard !next.inCheck(turn) else { continue }
                if piece.tired || move.castleRook.map({ board[$0]?.tired == true }) == true {
                    tired.append(move)
                } else if firstOnly { return [move] }
                else { ready.append(move) }
            }
        }
        return ready.isEmpty && !tired.isEmpty && inCheck(turn) ? tired : ready
    }

    func captured(by move: Move) -> Piece? {
        guard move.fusion == nil, move.castleRook == nil else { return nil }
        return board[move.enPassant ?? move.to]
    }

    // Only occupancy and terrain are needed for the king-safety simulation.
    mutating func relocate(_ move: Move) {
        var piece = board[move.from]!
        var rook = move.castleRook.flatMap { board[$0] }
        var used: Set<Int> = [move.from, move.to]
        board[move.from] = nil
        if let ep = move.enPassant { board[ep] = nil }
        if let r = move.castleRook {
            board[r] = nil
            used.formUnion([r, move.rookEnd])
            rook?.moved = true
            rook?.tired = rules.cooldown
            board[move.rookEnd] = rook
        }
        piece.moved = true
        piece.tired = rules.cooldown
        if let fusion = move.fusion, let partner = board[move.to] {
            piece.loyalty = (piece.loyalty + partner.loyalty) / 2
            piece.kind = fusion
            piece.fused = true
        } else if let promotion = move.promotion { piece.kind = promotion }
        board[move.to] = piece
        if rules.entropy {
            for square in used {
                visits[square] += 1
                if !open(square) { board[square] = nil }
            }
        }
    }
}
