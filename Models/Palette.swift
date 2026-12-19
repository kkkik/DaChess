import Foundation

struct Palette: Codable, Identifiable, Equatable {
    var name: String
    var light: String
    var dark: String
    var accent: String
    var backdrop: String
    var pieces: Finish?
    var ivory: String?
    var obsidian: String?
    var id: String { name }

    init(_ name: String, _ light: String, _ dark: String, _ accent: String, _ backdrop: String) {
        self.name = name
        self.light = light
        self.dark = dark
        self.accent = accent
        self.backdrop = backdrop
    }

    static let presets = [
        Palette("Meadow", "ECEED4", "77975A", "C6F28C", "111510"),
        Palette("Nebula", "E1E0FB", "7363AC", "C0B4FF", "100F20"),
        Palette("Ocean", "D8F5FF", "247993", "69E7FC", "091927"),
        Palette("Clay", "FCEAD4", "B16A55", "FFB28B", "1D1314"),
        Palette("Noir", "D9D9D9", "48484C", "F5F5F5", "0E0E11"),
        Palette("Orchid", "F3DDED", "874477", "EDA7E0", "241322"),
        Palette("Grove", "E3F3D8", "386553", "8DE4B4", "0D1915"),
        Palette("Denim", "E0E9FB", "536683", "B0D4FF", "0A1120"),
        Palette("Lagoon", "C9EBDF", "36797B", "72F4CA", "092126"),
        Palette("Amethyst", "E8DAFF", "73549C", "DCB8FF", "211531"),
        Palette("Ember", "FFE3CB", "A65540", "FFB387", "301617"),
        Palette("Glacier", "DCEFFB", "4375A5", "8EDCFF", "0B1932"),
        Palette("Matcha", "E6EDD0", "63835B", "CEEF92", "172819"),
        Palette("Saffron", "FFEDC0", "A97731", "FFD569", "282010"),
        Palette("Graphite", "E2E5E9", "5A6272", "F1F4FF", "18191F"),
        Palette("Rose", "FFE2EF", "AD587E", "FFAACC", "321627"),
        Palette("Cobalt", "D9E2FF", "465AC0", "A6BDFF", "111B40"),
        Palette("Walnut", "F4DAB4", "875D43", "F9CD98", "241911"),
        Palette("Mint", "DBFFFF", "328787", "63FFF6", "0A2421"),
        Palette("Dusk", "F1D9E8", "665888", "FFCAAB", "241F3B")
    ]

    var valid: Bool {
        guard Alias.valid(name), [light, dark, accent, backdrop, ivory ?? "FFFFFF", obsidian ?? "20212A"].allSatisfy({
            $0.utf8.count == 6 && $0.allSatisfy(\.isHexDigit) && UInt32($0, radix: 16) != nil
        }) else { return false }
        func luminance(_ hex: String) -> Double {
            let n = Int(hex, radix: 16)!
            func channel(_ shift: Int) -> Double {
                let c = Double((n >> shift) & 255) / 255
                return c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4)
            }
            return 0.2126 * channel(16) + 0.7152 * channel(8) + 0.0722 * channel(0)
        }
        return luminance(backdrop) < 0.12 && luminance(accent) > 0.32
            && luminance(light) - luminance(dark) > 0.18
            && luminance(ivory ?? "FFFFFF") - luminance(obsidian ?? "20212A") > 0.28
    }

    static func read(_ data: Data) -> Self? {
        guard data.count <= 4096, let palette = try? JSONDecoder().decode(Self.self, from: data),
              palette.valid else { return nil }
        return palette
    }
}

enum Finish: String, Codable, CaseIterable {
    case classic, porcelain, midnight, gold, jade, crystal

    var colors: (String, String) {
        switch self {
        case .classic: return ("FFFFFF", "353439")
        case .porcelain: return ("FFF6E7", "322F35")
        case .midnight: return ("D9F2FF", "192F62")
        case .gold: return ("FFE1A2", "3B2419")
        case .jade: return ("DBFFE7", "0C4944")
        case .crystal: return ("F6EEFF", "43277E")
        }
    }

    func title(_ l: Language) -> String {
        switch self {
        case .classic: return l("Classic", "كلاسيكي")
        case .porcelain: return l("Porcelain", "خزف")
        case .midnight: return l("Midnight", "منتصف الليل")
        case .gold: return l("Gold", "ذهبي")
        case .jade: return l("Jade", "يشم")
        case .crystal: return l("Crystal", "كريستال")
        }
    }
}
