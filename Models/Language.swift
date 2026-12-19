import Foundation

struct Language {
    let ar: Bool
    init(_ arabic: Bool) { ar = arabic }
    func callAsFunction(_ english: String, _ arabic: String) -> String { ar ? arabic : english }

    func side(_ s: Side) -> String { s == .white ? self("White", "الأبيض") : self("Black", "الأسود") }

    func piece(_ k: Kind) -> String {
        switch k {
        case .pawn: return self("Pawn", "بيدق")
        case .knight: return self("Knight", "حصان")
        case .bishop: return self("Bishop", "فيل")
        case .rook: return self("Rook", "رخ")
        case .king: return self("King", "ملك")
        case .queen: return self("Queen", "وزير")
        case .vanguard: return self("Vanguard", "الطليعة")
        case .archbishop: return self("Archbishop", "رئيس الأساقفة")
        case .chancellor: return self("Chancellor", "المستشار")
        case .empress: return self("Empress", "الإمبراطورة")
        }
    }

    func motion(_ k: Kind) -> String {
        switch k {
        case .bishop: return self("Slides diagonally", "يتحرك قطريًا")
        case .vanguard: return self("Knight + pawn step and capture", "حصان وخطوة بيدق وأخذه")
        case .archbishop: return self("Bishop + knight", "فيل وحصان")
        case .chancellor: return self("Rook + knight", "رخ وحصان")
        case .queen: return self("Rook + bishop", "رخ وفيل")
        case .empress: return self("Queen + one knight leap per 3 turns", "وزير وقفزة حصان كل ٣ أدوار")
        default: return piece(k)
        }
    }

    func result(_ state: ResultState) -> String {
        switch state {
        case .playing: return ""
        case .timeout(let winner): return side(winner) + self(" wins on time", " يفوز بالوقت")
        case .mate(let winner): return side(winner) + self(" wins · Checkmate", " يفوز • كش مات")
        case .stalemate: return self("Draw · Stalemate", "تعادل • خنق")
        case .repetition: return self("Draw · Threefold repetition", "تعادل • تكرار ثلاثي")
        case .fiftyMoves: return self("Draw · Fifty moves", "تعادل • خمسون نقلة")
        case .insufficient: return self("Draw · Insufficient material", "تعادل • قطع غير كافية")
        }
    }
}

extension Kind {
    var glyph: String {
        switch self {
        case .king: return "♚"
        case .queen, .empress: return "♛"
        case .rook, .chancellor: return "♜"
        case .bishop, .archbishop: return "♝"
        case .knight, .vanguard: return "♞"
        case .pawn: return "♟"
        }
    }
    var emblem: String {
        switch self {
        case .vanguard: return "chevron.up.2"
        case .archbishop: return "sparkles"
        case .chancellor: return "shield.fill"
        case .empress: return "bolt.fill"
        default: return "diamond.fill"
        }
    }
}
