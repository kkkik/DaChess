import SwiftUI
import UniformTypeIdentifiers

struct ThemeFile: FileDocument {
    static var readableContentTypes: [UTType] { [.json] }
    var palette: Palette
    init(_ palette: Palette) { self.palette = palette }
    init(configuration: ReadConfiguration) throws {
        guard let data = configuration.file.regularFileContents, let value = Palette.read(data)
        else { throw CocoaError(.fileReadCorruptFile) }
        palette = value
    }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        return FileWrapper(regularFileWithContents: try encoder.encode(palette))
    }
}

@MainActor
struct ThemeStudio: View {
    @Bindable var game: GameModel
    @State private var draft = Palette.presets[0]
    @State private var importing = false
    @State private var exporting = false
    @State private var failed = false
    var l: Language { game.lang }

    var body: some View {
        Form {
            Section {
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 86))], spacing: 14) {
                    ForEach(Palette.presets) { preset in
                        Button {
                            var chosen = preset
                            chosen.pieces = draft.pieces
                            chosen.ivory = draft.ivory
                            chosen.obsidian = draft.obsidian
                            draft = chosen
                            game.setTheme(chosen)
                        } label: {
                            VStack {
                                swatch(preset)
                                Text(preset.name).font(.caption)
                            }
                        }.buttonStyle(.plain)
                    }
                }
            }
            Section(l("Pieces", "القطع")) {
                HStack(spacing: 0) {
                    ForEach(0..<6, id: \.self) { i in
                        let kind: Kind = [.king, .queen, .bishop, .knight, .rook, .pawn][i]
                        Chessman(kind: kind, side: i.isMultiple(of: 2) ? .white : .black, theme: draft, size: 40)
                            .frame(maxWidth: .infinity, minHeight: 50)
                            .background(Color(hex: i.isMultiple(of: 2) ? draft.dark : draft.light))
                    }
                }.clipShape(RoundedRectangle(cornerRadius: 10))
                LazyVGrid(columns: [GridItem(.adaptive(minimum: 85))], spacing: 10) {
                    ForEach(Finish.allCases, id: \.self) { finish in
                        Button {
                            draft.pieces = finish
                            draft.ivory = nil
                            draft.obsidian = nil
                            game.setTheme(draft)
                        } label: {
                            sample(finish)
                        }.buttonStyle(.plain)
                    }
                }
                editor(l("White pieces", "قطع الأبيض"), pieceTint(.white))
                editor(l("Black pieces", "قطع الأسود"), pieceTint(.black))
                Button(l("Save piece colors", "حفظ ألوان القطع")) { game.setTheme(draft) }.disabled(!draft.valid)
            }
            Section(l("Custom theme", "مظهر مخصص")) {
                swatch(draft)
                TextField(l("Theme name", "اسم المظهر"), text: $draft.name)
                editor(l("Light squares", "فاتح"), $draft.light)
                editor(l("Dark squares", "داكن"), $draft.dark)
                editor(l("Accent", "تمييز"), $draft.accent)
                editor(l("Background", "خلفية"), $draft.backdrop)
                if !draft.valid {
                    Text(l("Use a short name, contrasting squares, a bright accent and dark background.",
                           "اختر اسمًا قصيرًا ومربعات متباينة ولون تمييز فاتحًا وخلفية داكنة."))
                        .font(.caption).foregroundStyle(.orange)
                }
                Button(l("Apply & save", "تطبيق وحفظ")) { game.setTheme(draft) }.disabled(!draft.valid)
            }
            Section("JSON") {
                Button(l("Import file", "استيراد ملف")) { importing = true }
                Button(l("Export file", "تصدير ملف")) { exporting = true }.disabled(!draft.valid)
            }
        }
        .navigationTitle(l("Themes", "المظاهر"))
        .onAppear { draft = game.theme }
        .fileImporter(isPresented: $importing, allowedContentTypes: [.json]) { result in
            do {
                let url = try result.get()
                let scoped = url.startAccessingSecurityScopedResource()
                defer { if scoped { url.stopAccessingSecurityScopedResource() } }
                let file = try FileHandle(forReadingFrom: url)
                defer { try? file.close() }
                guard let data = try file.read(upToCount: 4097), let p = Palette.read(data) else {
                    throw CocoaError(.fileReadCorruptFile)
                }
                draft = p
            } catch { failed = true }
        }
        .fileExporter(isPresented: $exporting, document: ThemeFile(draft),
                      contentType: .json, defaultFilename: "Dachess-Theme") { result in
            if case .failure = result { failed = true }
        }
        .alert(l("Cannot read or write this theme.", "تعذّرت قراءة أو كتابة المظهر."), isPresented: $failed) {
            Button(l("OK", "حسنًا")) {}
        }
    }

    private func pieceTint(_ side: Side) -> Binding<String> {
        Binding(get: {
            let pair = (draft.pieces ?? .porcelain).colors
            return side == .white ? draft.ivory ?? pair.0 : draft.obsidian ?? pair.1
        }, set: { value in
            if side == .white { draft.ivory = value } else { draft.obsidian = value }
        })
    }

    private func sample(_ finish: Finish) -> some View {
        var p = draft
        p.pieces = finish
        p.ivory = nil
        p.obsidian = nil
        return VStack(spacing: 3) {
            HStack(spacing: -8) {
                Chessman(kind: .knight, side: .white, theme: p, size: 40)
                Chessman(kind: .knight, side: .black, theme: p, size: 40)
            }
            Text(finish.title(l)).font(.caption)
        }.frame(maxWidth: .infinity).padding(.vertical, 8)
            .background(.white.opacity((draft.pieces ?? .porcelain) == finish ? 0.22 : 0.05),
                        in: RoundedRectangle(cornerRadius: 14))
    }

    private func swatch(_ p: Palette) -> some View {
        HStack(spacing: 0) {
            Color(hex: p.light)
            Color(hex: p.dark)
            Color(hex: p.accent)
            Color(hex: p.backdrop)
        }.frame(height: 40).clipShape(RoundedRectangle(cornerRadius: 10))
    }

    private func editor(_ title: String, _ value: Binding<String>) -> some View {
        ColorPicker(title, selection: Binding(get: { Color(hex: value.wrappedValue) }, set: { color in
            let c = color.resolve(in: EnvironmentValues())
            let rgb = [c.red, c.green, c.blue].map { Int((max(0, min(1, $0)) * 255).rounded()) }
            value.wrappedValue = String(format: "%02X%02X%02X", rgb[0], rgb[1], rgb[2])
        }), supportsOpacity: false)
    }
}
