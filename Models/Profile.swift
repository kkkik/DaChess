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
        Bot("🐇", "Rabbit", "الأرنب", 300, .knight),
        Bot("🐈", "Cat", "القط", 500, .pawn),
        Bot("🐼", "Panda", "الباندا", 650, .bishop),
        Bot("🦊", "Fox", "الثعلب", 800, .queen),
        Bot("🐢", "Turtle", "السلحفاة", 950, .rook),
        Bot("🐙", "Octopus", "الأخطبوط", 1100, .knight),
        Bot("🦉", "Owl", "البومة", 1250, .bishop),
        Bot("🐺", "Wolf", "الذئب", 1400, .rook),
        Bot("🦅", "Falcon", "الصقر", 1550, .queen),
        Bot("🐆", "Cheetah", "الفهد", 1700, .knight),
        Bot("🪐", "Orbit", "المدار", 1850, .pawn),
        Bot("♟", "BobbyFischer", "BobbyFischer", 2000, .bishop),
        Bot("🐉", "Dragon", "التنين", 2200, .queen),
        Bot("🐈‍⬛", "Stockcat", "Stockcat", 2400, .rook)
    ]
}
