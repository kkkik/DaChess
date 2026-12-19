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
                            draft = preset
                            game.setTheme(preset)
                        } label: {
                            VStack {
                                swatch(preset)
                                Text(preset.name).font(.caption)
                            }
                        }.buttonStyle(.plain)
                    }
                }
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
