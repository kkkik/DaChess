import Foundation

enum GameKind: String, Codable, CaseIterable {
    case standard, catalog, intelligence

    func title(_ l: Language) -> String {
        switch self {
        case .standard: return l("Standard", "اعتيادي")
        case .catalog: return "Chess1048"
        case .intelligence: return l("Intelligence", "شطرنج الذكاء")
        }
    }
}

enum Start {
    static let range = 0..<1048

    static func daily(_ date: Date = Date()) -> Int {
        let day = Int(floor(date.timeIntervalSince1970 / 86400))
        return ((day * 619) % range.count + range.count) % range.count
    }

    // Scharnagl numbering. The final three vacancies must read R K R.
    static func rank(_ id: Int) -> [Kind] {
        precondition((0..<960).contains(id))
        var slots = [Kind?](repeating: nil, count: 8)
        var n = id
        slots[2 * (n % 4) + 1] = .bishop
        n /= 4
        slots[2 * (n % 4)] = .bishop
        n /= 4
        func vacant() -> [Int] { slots.indices.filter { slots[$0] == nil } }
        slots[vacant()[n % 6]] = .queen
        n /= 6
        let pairs = (0..<4).flatMap { i in ((i + 1)..<5).map { (i, $0) } }
        let pair = pairs[n], free = vacant()
        slots[free[pair.0]] = .knight
        slots[free[pair.1]] = .knight
        for (square, kind) in zip(vacant(), [Kind.rook, .king, .rook]) {
            slots[square] = kind
        }
        return slots.compactMap { $0 }
    }

    static func board(_ id: Int) -> [Piece?] {
        precondition(range.contains(id))
        let back = rank(id < 960 ? id : 518)
        let layout = (id - 960) % 8, pattern = (id - 960) / 8
        let outposts: [[Int: Int]] = [
            [:], [1: 2], [6: 5], [1: 2, 6: 5], [5: 7],
            [2: 0], [2: 0, 5: 7], [1: 2, 5: 7]
        ]
        var result = [Piece?](repeating: nil, count: 64)
        for side in Side.allCases {
            func index(_ file: Int, _ rank: Int) -> Int {
                (side.home + side.step * rank) * 8 + file
            }
            for file in 0..<8 {
                let out = id >= 960 ? outposts[layout][file] : nil
                let dest = index(out ?? file, out == nil ? 0 : 2)
                result[dest] = Piece(id: index(file, 0), kind: back[file], side: side, moved: out != nil)
                var height = 1
                if id >= 960 {
                    switch file {
                    case 1: height = pattern == 9 ? 3 : 2
                    case 6: height = pattern == 10 ? 3 : 2
                    case 3: height += pattern < 9 ? pattern % 3 : 0
                    case 4: height += pattern < 9 ? pattern / 3 : 0
                    default: break
                    }
                }
                result[index(file, height)] = Piece(id: index(file, 1), kind: .pawn,
                                                   side: side, moved: height != 1)
            }
        }
        return result
    }
}
