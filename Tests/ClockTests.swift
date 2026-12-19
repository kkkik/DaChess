import XCTest
@testable import ChessCore

final class ClockTests: XCTestCase {
    let start = Date(timeIntervalSince1970: 100)
    func testFlagAndIncrement() throws {
        var m = Match(position: Position(id: 518), practice: true, bot: false,
                      tempo: Tempo(seconds: 10, increment: 2), now: start)
        let reply = Move(from: 52, to: 36)
        XCTAssertTrue(m.play(Move(from: 12, to: 28), at: start + 3))
        XCTAssertEqual(m.clock?.left(.white, at: start + 5), 9)
        XCTAssertEqual(m.clock?.left(.black, at: start + 5), 8)
        XCTAssertFalse(m.play(reply, at: start + 13))
        XCTAssertEqual(m.result(m.position.legal(), at: start + 13), .timeout(.white))
        m.undo(at: start + 20)
        XCTAssertEqual(m.clock?.left(.white, at: start + 22), 8)
        XCTAssertEqual(m.clock?.left(.black, at: start + 22), 10)
    }

    func testClockStorageAndHandoff() throws {
        var clock = try XCTUnwrap(DuelClock(Tempo(seconds: 30), now: start))
        clock.freeze(at: start + 5)
        let saved = try JSONDecoder().decode(DuelClock.self, from: JSONEncoder().encode(clock))
        XCTAssertEqual(saved.left(.white, at: start + 100), 25)
        XCTAssertNil(DuelClock(Tempo()))
        XCTAssertFalse(Tempo(seconds: -1).valid)
        XCTAssertEqual(DuelClock.format(8.75), "0:08.8")
        XCTAssertEqual(DuelClock.format(300), "5:00")
    }
}
