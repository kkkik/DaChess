import Foundation
import XCTest
@testable import ChessCore

final class EngineTests: XCTestCase {
    func empty(_ rules: Rules = Rules(), white: Int = 4, black: Int = 60) -> Position {
        var p = Position(id: 518, rules: rules)
        p.board = [Piece?](repeating: nil, count: 64)
        p.board[white] = Piece(id: white, kind: .king, side: .white)
        p.board[black] = Piece(id: black, kind: .king, side: .black)
        return p
    }

    func testCatalog() {
        var seen = Set<String>()
        for id in Start.range {
            let p = Position(id: id)
            let signature = p.board.map { $0?.kind.rawValue ?? "." }.joined()
            XCTAssertTrue(seen.insert(signature).inserted, "Duplicate #\(id)")
            XCTAssertEqual(p.board.compactMap { $0 }.count, 32)
            for i in 0..<32 {
                XCTAssertEqual(p.board[i]?.kind, p.board[i ^ 56]?.kind)
            }
            XCTAssertFalse(p.inCheck(.white) || p.inCheck(.black), "#\(id)")
            XCTAssertFalse(p.legal().isEmpty)
            let rooks = (0..<8).filter { p.board[$0]?.kind == .rook }
            XCTAssertEqual(rooks.count, 2)
            XCTAssertTrue((rooks[0]...rooks[1]).contains(p.king(.white)!))
            let bishops = (0..<32).filter { p.board[$0]?.kind == .bishop }
            XCTAssertEqual(Set(bishops.map { ($0 / 8 + $0 % 8) % 2 }).count, 2)
        }
        XCTAssertEqual(seen.count, 1048)
        XCTAssertEqual(Start.rank(518).map(\.rawValue).joined(), "RNBQKBNR")
        XCTAssertEqual(Start.rank(0).map(\.rawValue).joined(), "BBQNNRKR")
        XCTAssertEqual(Start.rank(959).map(\.rawValue).joined(), "RKRNNQBB")
        XCTAssertEqual(Set((0..<1048).map { Start.daily(Date(timeIntervalSince1970: Double($0 * 86400))) }).count, 1048)
    }

    func testClassicalPerft() {
        func count(_ p: Position, depth: Int) -> Int {
            let moves = p.legal()
            if depth == 1 { return moves.count }
            return moves.reduce(0) { total, move in
                var next = p
                next.advance(move)
                return total + count(next, depth: depth - 1)
            }
        }
        XCTAssertEqual(count(Position(id: 518), depth: 3), 8902)
    }

    func testChess960Castles() {
        for id in 0..<960 {
            let back = Start.rank(id)
            for r in back.indices where back[r] == .rook {
                let k = back.firstIndex(of: .king)!
                var p = empty(white: k)
                p.board[r] = Piece(id: r, kind: .rook, side: .white)
                guard let m = p.legal().first(where: { $0.castleRook == r }) else {
                    XCTFail("Castle missing \(id)"); continue
                }
                p.advance(m)
                XCTAssertEqual(p.board[r < k ? 2 : 6]?.kind, .king)
                XCTAssertEqual(p.board[r < k ? 3 : 5]?.kind, .rook)
            }
        }
        var p = empty()
        p.board[7] = Piece(id: 7, kind: .rook, side: .white)
        p.board[61] = Piece(id: 61, kind: .rook, side: .black)
        XCTAssertFalse(p.legal().contains { $0.castleRook == 7 })
    }

    func testEnPassantAndPromotion() {
        var p = empty()
        p.board[36] = Piece(id: 36, kind: .pawn, side: .white)
        p.board[51] = Piece(id: 51, kind: .pawn, side: .black)
        p.turn = .black
        p.advance(Move(from: 51, to: 35))
        let ep = Move(from: 36, to: 43, enPassant: 35)
        XCTAssertTrue(p.legal().contains(ep))
        p.board[60] = Piece(id: 60, kind: .rook, side: .black)
        p.board[63] = Piece(id: 63, kind: .king, side: .black)
        XCTAssertFalse(p.legal().contains(ep))
        p.board[60] = nil
        p.advance(ep)
        XCTAssertNil(p.board[35])
        p.turn = .white
        p.board[48] = Piece(id: 48, kind: .pawn, side: .white)
        XCTAssertEqual(p.legal().filter { $0.from == 48 }.compactMap(\.promotion), Kind.promotions)
    }

    func testFusionAndLeaps() throws {
        for (a, b, product) in Kind.recipes {
            var p = empty(Rules(fusion: true))
            let to = a == .bishop ? 25 : 24
            p.board[16] = Piece(id: 16, kind: a, side: .white)
            p.board[to] = Piece(id: to, kind: b, side: .white)
            let m = try XCTUnwrap(p.legal().first { $0.fusion == product })
            p.advance(m)
            XCTAssertEqual(p.board[m.to]?.kind, product)
            XCTAssertEqual(p.turn, .black)
            XCTAssertEqual(b.fused(with: a), product)
        }
        var p = empty()
        p.board[18] = Piece(id: 18, kind: .empress, side: .white)
        p.advance(Move(from: 18, to: 35))
        XCTAssertFalse(p.control(35).contains(18))
        for i in 0..<2 {
            p.turn = .white
            p.advance(Move(from: 35 + i, to: 36 + i))
        }
        XCTAssertTrue(p.control(37).contains(20))
    }

    func testTerrain() {
        var p = empty(Rules(entropy: true))
        p.board[0] = Piece(id: 0, kind: .rook, side: .white)
        p.visits[8] = 3
        XCTAssertFalse(p.control(0).contains(16))
        p.board[0]?.kind = .knight
        XCTAssertTrue(p.control(0).contains(17))
        p.visits[0] = 2
        p.visits[17] = 2
        p.visits[5] = 2
        XCTAssertFalse(p.legal().contains { $0.to == 5 })
        p.advance(Move(from: 0, to: 17))
        XCTAssertFalse(p.open(17) || p.open(0))
        XCTAssertNil(p.board[17])
    }

    func testRefusalAndRecovery() {
        var p = empty(Rules(rebels: true))
        p.board[8] = Piece(id: 8, kind: .pawn, side: .white, loyalty: 15)
        p.board[56] = Piece(id: 56, kind: .rook, side: .black)
        p.advance(Move(from: 4, to: 5))
        XCTAssertTrue(p.board[8]!.refusing)
        p.advance(Move(from: 60, to: 59))
        XCTAssertFalse(p.legal().contains { $0.from == 8 })
        p.advance(Move(from: 5, to: 4))
        XCTAssertFalse(p.board[8]!.refusing)
        XCTAssertEqual(p.board[8]?.loyalty, 15)
    }

    func testCooldownEmergency() {
        var p = empty(Rules(cooldown: true))
        p.board[4]?.tired = true
        XCTAssertTrue(p.legal().isEmpty)
        p.board[12] = Piece(id: 12, kind: .rook, side: .black)
        XCTAssertTrue(p.legal().contains { $0.to == 12 })
        p.board[8] = Piece(id: 8, kind: .rook, side: .white)
        XCTAssertFalse(p.legal().contains { $0.from == 4 })
        p.advance(Move(from: 8, to: 12))
        XCTAssertTrue(p.board[12]!.tired)
        XCTAssertFalse(p.board[4]!.tired)
    }

    func testGhostAndFog() throws {
        var p = Position(id: 518, rules: Rules(fog: true, ghosts: true))
        XCTAssertFalse(p.visible(to: .white).contains(60))
        XCTAssertTrue(p.visible(to: .white).contains(28))
        XCTAssertFalse(p.ghostReady)
        p.ply = 6
        let ghost = try XCTUnwrap(p.ghostOptions(using: p.legal()).first { $0.square == 28 })
        XCTAssertTrue(p.place(ghost))
        XCTAssertFalse(p.place(ghost))
        XCTAssertNil(p.board[28])
        p.advance(Move(from: 8, to: 16))
        p.board[45] = Piece(id: 45, kind: .knight, side: .black)
        XCTAssertTrue(p.probe(from: 45, to: 28))
        XCTAssertTrue(p.ghosts.isEmpty)
        XCTAssertEqual(p.ply, 7)
    }

    func testEndingsUndoAndSerialization() throws {
        var m = Match(position: Position(id: 518), practice: true, bot: false)
        for (from,to) in [(13,21),(52,36),(14,30),(59,31)] {
            XCTAssertTrue(m.play(Move(from: from, to: to)))
        }
        XCTAssertEqual(m.result(m.position.legal()), .mate(.black))
        let saved = try JSONDecoder().decode(Match.self, from: JSONEncoder().encode(m))
        XCTAssertEqual(saved.position, m.position)
        m.undo()
        XCTAssertEqual(m.records.count, 3)
        XCTAssertFalse(m.canUndo)
        var n = Match(position: Position(id: 518), practice: true, bot: true)
        for _ in 0..<2 {
            for (from,to) in [(1,18),(57,42),(18,1),(42,57)] {
                XCTAssertTrue(n.play(Move(from: from, to: to)))
            }
        }
        XCTAssertEqual(n.result(n.position.legal()), .repetition)
        XCTAssertFalse(n.canUndo)
    }

    func testPreferencesAndBots() throws {
        XCTAssertTrue(Alias.valid("القط 12"))
        XCTAssertFalse(Alias.valid(" "))
        XCTAssertTrue(Palette.presets.allSatisfy(\.valid))
        XCTAssertNil(Palette.read(Data(repeating: 0, count: 4097)))
        var rating = Rating()
        rating.update(against: 1000, score: 1)
        XCTAssertEqual(rating.elo, 1016)
        for (index, bot) in Bot.roster.enumerated() {
            let p = Position(id: index * 73, rules: .chaos)
            let decision = try XCTUnwrap(Search(bot: bot, elo: 500).choose(p))
            XCTAssertTrue(p.legal().contains(decision.move))
        }
    }
}
