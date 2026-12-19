import Foundation
import XCTest
@testable import ChessCore

final class PlayTests: XCTestCase {
    func testMixedGamesPreserveInvariants() {
        var seed: UInt64 = 4848
        for id in [0, 192, 518, 959, 960, 977, 1027, 1047] {
            var p = Position(id: id, rules: .chaos)
            for _ in 0..<90 {
                let moves = p.legal()
                if moves.isEmpty { break }
                let side = p.turn
                seed = seed &* 6364136223846793005 &+ 1
                if let ghost = p.ghostOptions(using: moves).first { XCTAssertTrue(p.place(ghost)) }
                let move = moves[Int(seed % UInt64(moves.count))]
                p.advance(move)
                XCTAssertFalse(p.inCheck(side))
                XCTAssertEqual(p.board.filter { $0?.kind == .king }.count, 2)
                XCTAssertTrue(p.board.indices.allSatisfy { p.open($0) || p.board[$0] == nil })
                let pieces = p.board.compactMap { $0 }
                XCTAssertEqual(Set(pieces.map(\.id)).count, pieces.count)
                XCTAssertTrue(pieces.allSatisfy { (0...100).contains($0.loyalty) })
                XCTAssertTrue(p.ghosts.allSatisfy { p.board[$0.square] == nil && p.open($0.square) })
            }
        }
    }

    func testBotTakesMate() throws {
        var p = Position(id: 518)
        for (from, to) in [(13,21), (52,36), (14,30)] {
            p.advance(Move(from: from, to: to))
        }
        let search = Search(bot: Bot.roster.last!, elo: 2600)
        let move = try XCTUnwrap(search.choose(p)?.move)
        XCTAssertEqual(move, Move(from: 59, to: 31))
    }

    func testThemeAndNicknameValidation() throws {
        XCTAssertNil(OnlineClient.endpoint("http://example.org/match"))
        XCTAssertNil(OnlineClient.endpoint("https://user:pass@example.org/match"))
        XCTAssertNotNil(OnlineClient.endpoint("https://example.org/match"))
        XCTAssertFalse(Alias.valid("bad\nname"))
        XCTAssertFalse(Alias.valid("A\u{202e}name"))
        XCTAssertFalse(Alias.valid("123456789012345678901"))
        let sample = Palette.presets[0]
        XCTAssertEqual(Palette.read(try JSONEncoder().encode(sample)), sample)
        var bad = sample
        bad.dark = bad.light
        XCTAssertFalse(bad.valid)
    }

    @MainActor
    func testViewModelAndPersistence() async {
        let defaults = UserDefaults.standard
        let previous = ["alias", "local.v1"].map { ($0, defaults.object(forKey: $0)) }
        defer {
            for (key, value) in previous { defaults.set(value, forKey: key) }
        }
        let model = GameModel()
        model.mode = .local
        model.startMode = .number
        model.number = "1048"
        model.name = "لاعب"
        XCTAssertFalse(model.ready)
        model.number = "518"
        model.practice = true
        model.begin()
        model.tap(12)
        XCTAssertTrue(model.targets.contains { $0.to == 28 })
        model.tap(28)
        XCTAssertTrue(model.pass)
        model.home()
        let loaded = GameModel()
        loaded.resume()
        XCTAssertTrue(loaded.pass)
        XCTAssertEqual(loaded.match?.position.board[28]?.kind, .pawn)
        loaded.pass = false
        loaded.undo()
        XCTAssertEqual(loaded.match?.position.board[12]?.kind, .pawn)
        XCTAssertFalse(loaded.match?.canUndo ?? true)
    }
}
