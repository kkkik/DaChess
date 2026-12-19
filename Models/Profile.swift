import Foundation

struct Rating: Codable, Equatable {
    var elo = 1000
    var games = 0
    var wins = 0
    var draws = 0

    mutating func update(against opponent: Int, score: Double) {
        let expected = 1 / (1 + pow(10, Double(opponent - elo) / 400))
        elo = max(100, elo + Int((32 * (score - expected)).rounded()))
        games += 1
        if score == 1 { wins += 1 }
        if score == 0.5 { draws += 1 }
    }
}

enum Alias {
    static func clean(_ raw: String) -> String {
        let allowed = CharacterSet.letters.union(.decimalDigits).union(.nonBaseCharacters)
            .union(CharacterSet(charactersIn: " _-"))
        return String(String(raw.unicodeScalars.filter { allowed.contains($0) }).prefix(20))
            .trimmingCharacters(in: .whitespaces)
    }

    static func valid(_ raw: String) -> Bool {
        raw.utf8.count <= 80 && clean(raw) == raw && raw.rangeOfCharacter(from: .alphanumerics) != nil
    }
}

struct Bot: Identifiable, Codable, Equatable {
    let icon: String
    let name: String
    let arabic: String
    let elo: Int
    let focus: Kind
    var id: String { name }

    init(_ icon: String, _ name: String, _ arabic: String, _ elo: Int, _ focus: Kind) {
        self.icon = icon
        self.name = name
        self.arabic = arabic
        self.elo = elo
        self.focus = focus
    }

    static let roster = [
        Bot("BF", "Bobby Fischer", "بوبي فيشر", 1700, .bishop),
        Bot("MC", "Magnus Carlsen", "ماغنوس كارلسن", 1900, .pawn),
        Bot("JB", "John Bartholomew", "جون بارثولوميو", 1100, .rook),
        Bot("GK", "Garry Kasparov", "غاري كاسباروف", 1800, .knight)
    ]

    func style(_ l: Language) -> String {
        switch icon {
        case "BF": return l("Open diagonals", "أقطار مفتوحة")
        case "MC": return l("Positional", "تمركزي")
        case "GK": return l("Attacking", "هجومي")
        default: return l("Solid defense", "دفاع متين")
        }
    }
}
