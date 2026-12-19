import Foundation

enum Side: Int, Codable, CaseIterable {
    case white, black
    var other: Self { self == .white ? .black : .white }
    var step: Int { self == .white ? 1 : -1 }
    var home: Int { self == .white ? 0 : 7 }
}

enum Kind: String, Codable, CaseIterable {
    case pawn = "P", knight = "N", bishop = "B", rook = "R", queen = "Q", king = "K"
    case vanguard = "V", archbishop = "A", chancellor = "C", empress = "E"

    var value: Int {
        switch self {
        case .pawn: return 100
        case .knight: return 320
        case .bishop: return 335
        case .rook: return 500
        case .queen: return 925
        case .king: return 20000
        case .vanguard: return 425
        case .archbishop: return 725
        case .chancellor: return 860
        case .empress: return 1100
        }
    }

    static let promotions: [Self] = [.queen, .rook, .bishop, .knight]
    static let recipes: [(Self, Self, Self)] = [
        (.pawn, .pawn, .bishop), (.pawn, .knight, .vanguard),
        (.bishop, .knight, .archbishop), (.rook, .knight, .chancellor),
        (.rook, .bishop, .queen), (.queen, .pawn, .empress)
    ]

    func fused(with other: Self) -> Self? {
        Self.recipes.first { a, b, _ in
            (a == self && b == other) || (b == self && a == other)
        }?.2
    }
}

struct Piece: Codable, Equatable, Identifiable {
    // Stable identity through moves, promotion and fusion.
    let id: Int
    var kind: Kind
    let side: Side
    var moved = false
    var loyalty = 100
    var refusing = false
    var tired = false
    var leapWait = 0
    var fused = false
}

struct Rules: Equatable, Codable {
    var fusion = false
    var entropy = false
    var rebels = false
    var fog = false
    var ghosts = false
    var cooldown = false

    static let chaos = Self(fusion: true, entropy: true, rebels: true,
                            fog: true, ghosts: true, cooldown: true)
}

struct Move: Equatable, Codable, Hashable {
    let from: Int
    let to: Int
    var promotion: Kind?
    var fusion: Kind?
    var castleRook: Int?
    var enPassant: Int?

    // Castling uses king-to-rook input even if the king is already on c/g.
    var target: Int { castleRook ?? to }
    // If the king travels at least two files, its landing square cannot also
    // describe a normal king move. Keep king-to-rook input for every layout.
    func accepts(_ square: Int) -> Bool {
        square == target || (castleRook != nil && square == to && abs(from - to) >= 2)
    }
    var rookEnd: Int { to + (to % 8 == 6 ? -1 : 1) }
}

struct Ghost: Codable, Equatable {
    let side: Side
    let kind: Kind
    let square: Int
}

struct Loss: Equatable, Codable {
    let side: Side
    let square: Int
    let attacker: Int
}

struct Record: Equatable, Codable {
    let side: Side
    let notation: String
    var captured: Kind?
    var consumed: Kind?
    var collapsed: Kind?
    var move: Move?
    var illusions: [Ghost]?
}

enum ResultState: Equatable {
    case playing, resigned(Side), timeout(Side), mate(Side), stalemate, repetition, fiftyMoves, insufficient
}

func offset(_ square: Int, _ dx: Int, _ dy: Int) -> Int? {
    let x = square % 8 + dx, y = square / 8 + dy
    guard (0..<8).contains(x), (0..<8).contains(y) else { return nil }
    return y * 8 + x
}

func coordinate(_ square: Int) -> String {
    String(UnicodeScalar(97 + square % 8)!) + String(square / 8 + 1)
}

func distance(_ a: Int, _ b: Int) -> Int {
    max(abs(a % 8 - b % 8), abs(a / 8 - b / 8))
}
