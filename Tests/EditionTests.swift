import Foundation
import XCTest
@testable import ChessCore

final class EditionTests: XCTestCase {
    @MainActor
    func testModeSelectionAndResigningBotGame() async {
        let store = UserDefaults.standard
        let old = ["local.v1","alias","sounds"].map { ($0, store.object(forKey: $0)) }
        defer { for (key,value) in old { store.set(value, forKey: key) } }
        let game = GameModel()
        game.name = "Nova"
        game.sound = false
        XCTAssertEqual(game.variant, .standard)
        game.choose(.intelligence)
        XCTAssertTrue(game.rules.fusion)
        game.choose(.standard)
        XCTAssertEqual(game.rules, Rules())
        let initial = game.local.rating.games
        game.begin()
        XCTAssertEqual(game.match?.position.board, Start.board(518))
        XCTAssertEqual(game.legal.count, 20)
        game.submit(Move(from: 12, to: 28))
        game.resign()
        XCTAssertEqual(game.result, .resigned(.black))
        XCTAssertFalse(game.busy)
        XCTAssertFalse(game.interactive)
        XCTAssertEqual(game.local.rating.games, initial + 1)
        game.home()
        game.resume()
        XCTAssertEqual(game.result, .resigned(.black))
        XCTAssertEqual(game.local.rating.games, initial + 1)
    }

    func testIntelligenceAndMergeLadder() {
        var match = Match(position: Position(id: 518, kind: .intelligence), practice: true, bot: false)
        for side in Side.allCases {
            let pieces = match.position.board.compactMap { $0 }.filter { $0.side == side }
            XCTAssertEqual(pieces.filter { $0.kind == .pawn }.count, 16)
            XCTAssertEqual(pieces.filter { $0.kind == .chancellor }.count, 2)
            XCTAssertEqual(pieces.filter { $0.kind == .queen }.count, 1)
            XCTAssertFalse(match.position.inCheck(side))
        }
        XCTAssertTrue(match.play(Move(from: 8, to: 16, fusion: .knight)))
        match.undo()
        XCTAssertTrue(match.play(Move(from: 8, to: 16, fusion: .bishop)))
        XCTAssertTrue(match.play(Move(from: 40, to: 32)))
        XCTAssertTrue(match.play(Move(from: 9, to: 16, fusion: .rook)))
        XCTAssertTrue(match.play(Move(from: 41, to: 33)))
        XCTAssertTrue(match.play(Move(from: 16, to: 17, fusion: .queen)))
        XCTAssertEqual(match.position.board[17]?.kind, .queen)
        XCTAssertFalse(Position(id: 518, kind: .standard).legal().contains { $0.fusion != nil })
    }

    func testResignationFreezesClockAndCannotBeReversed() {
        var m = Match(position: Position(id: 0), practice: true, bot: false, tempo: Tempo(seconds: 30))
        XCTAssertTrue(m.play(m.position.legal()[0]))
        XCTAssertTrue(m.resign(.black))
        XCTAssertFalse(m.canUndo)
        XCTAssertNil(m.clock?.active)
        XCTAssertFalse(m.resign(.white))
        XCTAssertFalse(m.play(m.position.legal()[0]))
        XCTAssertEqual(m.result([], at: Date()+500), .resigned(.white))
    }

    func testGradesAndAudio() {
        let move = Move(from: 8, to: 16)
        for (loss, expected) in [(100,Grade.bad),(99,.good),(20,.strong),(0,.strong)] {
            let c = Comparison(best: move, score: 140, playedScore: 140-loss, depth: 3)
            XCTAssertEqual(c.grade(sacrifice: false), expected)
        }
        let best = Comparison(best: move, score: 80, playedScore: 79, depth: 3)
        XCTAssertEqual(best.grade(sacrifice: true), .brilliant)
        let castle = Move(from: 4, to: 6, castleRook: 7)
        XCTAssertTrue(castle.accepts(6))
        XCTAssertTrue(castle.accepts(7))
        XCTAssertFalse(Move(from: 5, to: 6, castleRook: 7).accepts(6))
        XCTAssertEqual(Cue.forMove(castle, capture: false, check: false, result: .playing), .castle)
        XCTAssertEqual(Cue.forMove(move, capture: false, check: false, result: .playing), .move)
        XCTAssertEqual(Cue.forMove(move, capture: true, check: false, result: .playing), .capture)
        XCTAssertEqual(Cue.forMove(move, capture: true, check: true, result: .playing), .check)
        XCTAssertEqual(Cue.forMove(move, capture: true, check: true, result: .mate(.white)), .mate)
    }

    func testReviewFindsMateThreatEvenAfterBotDeadline() throws {
        var p = Position(id: 518, kind: .standard)
        for (a,b) in [(12,28),(52,36),(5,26),(57,42),(3,39)] {
            p.advance(Move(from: a, to: b))
        }
        let played = Move(from: 62, to: 45)
        let moves = p.legal()
        let expired = Search(bot: Bot.roster[0], elo: 200, budget: 0)
        let fresh = Search(bot: Bot.roster.last!, elo: 2600)
        let first = try XCTUnwrap(expired.compare(p, played: played, legal: moves))
        let second = try XCTUnwrap(fresh.compare(p, played: played, legal: moves))
        XCTAssertGreaterThanOrEqual(first.depth, 2)
        XCTAssertLessThanOrEqual(first.playedScore, -500_000)
        XCTAssertEqual(first.grade(sacrifice: false), .bad)
        XCTAssertNotEqual(first.best, played)
        XCTAssertEqual(first.best, second.best)
        XCTAssertEqual(first.depth, second.depth)
        XCTAssertEqual(first.playedScore, second.playedScore)
        XCTAssertEqual(first.score, second.score)
    }

    func testReviewReplayAndGroqValidation() async throws {
        var match = Match(position: Position(id: 518, kind: .standard), practice: false, bot: true)
        for (a,b) in [(12,28),(52,36),(5,26),(57,42),(3,39),(62,45),(39,53)] {
            XCTAssertTrue(match.play(Move(from: a, to: b)))
        }
        XCTAssertEqual(match.result(match.position.legal()), .mate(.white))
        let copy = try JSONDecoder().decode(Match.self, from: JSONEncoder().encode(match))
        let rows = try await Reviewer.analyze(copy)
        XCTAssertEqual(rows.count, 7)
        XCTAssertEqual(rows.last?.board(best: false).board, match.position.board)
        XCTAssertEqual(rows.last?.grade, .strong)
        XCTAssertTrue(rows.allSatisfy { $0.before.legal().contains($0.comparison.best) })
        let body = try Groq.payload(rows, range: 2..<4, result: .mate(.white), l: Language(true))
        let content = String(decoding: body, as: UTF8.self)
        XCTAssertTrue(content.contains(rows[0].notation))
        XCTAssertTrue(content.contains(rows[6].notation))
        XCTAssertTrue(content.contains("Arabic"))
        XCTAssertFalse(content.contains("Nova"))
        func envelope(_ ply: Int) throws -> Data {
            let note: [String: Any] = ["ply":ply, "grade":rows[0].grade.rawValue, "explanation":"تطوير"]
            let message = try JSONSerialization.data(withJSONObject: ["summary":"مثال", "notes":[note]])
            return try JSONSerialization.data(withJSONObject: ["choices":[["message":["content":String(decoding: message, as: UTF8.self)]]]])
        }
        let result = try Groq.decode(envelope(1), rows: rows, range: 0..<1)
        XCTAssertEqual(result.notes.first?.explanation, "تطوير")
        XCTAssertThrowsError(try Groq.decode(envelope(2), rows: rows, range: 0..<1))
        XCTAssertThrowsError(try Groq.decode(Data(), rows: rows, range: 0..<1))
    }
}
