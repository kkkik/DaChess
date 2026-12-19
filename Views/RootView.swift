import SwiftUI

extension Color {
    init(hex: String) {
        let value = Int(hex, radix: 16) ?? 0
        self.init(red: Double((value >> 16) & 255) / 255,
                  green: Double((value >> 8) & 255) / 255,
                  blue: Double(value & 255) / 255)
    }
}

extension View {
    @ViewBuilder
    func frosted(_ radius: CGFloat = 24) -> some View {
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        #if compiler(>=6.2)
        if #available(iOS 26, *) {
            self.glassEffect(.regular, in: shape)
        } else {
            self.background(.ultraThinMaterial, in: shape)
                .overlay(shape.stroke(.white.opacity(0.14), lineWidth: 1))
        }
        #else
        self.background(.ultraThinMaterial, in: shape)
            .overlay(shape.stroke(.white.opacity(0.14), lineWidth: 1))
        #endif
    }

    func panel() -> some View { self.padding(18).frosted() }
}

struct MainButton: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.headline).padding(.vertical, 16).frame(maxWidth: .infinity)
            .foregroundStyle(.black).background(.tint, in: Capsule())
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
    }
}

enum Sheet: String, Identifiable {
    case themes, guide, history
    var id: String { rawValue }
}

@MainActor
struct RootView: View {
    @Bindable var game: GameModel
    @State private var sheet: Sheet?
    @State private var confirm = false
    @Environment(\.scenePhase) private var phase
    var l: Language { game.lang }

    var body: some View {
        ZStack {
            backdrop
            VStack(spacing: 8) {
                header
                if game.waiting {
                    Spacer()
                    ProgressView().controlSize(.large)
                    Text(l("Finding a player…", "نبحث عن لاعب…")).font(.title2.bold())
                    Button(l("Cancel", "إلغاء")) { game.home() }
                    Spacer()
                } else if game.pass {
                    Spacer()
                    Image(systemName: "iphone.gen3.radiowaves.left.and.right").font(.largeTitle)
                    Text(l("Pass to ", "مرّر الجهاز إلى ") + l.side(game.viewer)).font(.title.bold())
                    Button(l("Show board", "اعرض الرقعة")) { game.pass = false }
                        .buttonStyle(MainButton()).padding(24)
                    Spacer()
                } else if game.match != nil {
                    GameView(game: game, sheet: $sheet)
                } else {
                    Lobby(game: game)
                }
            }
            .frame(maxWidth: 950)
            if phase != .active && game.match != nil {
                Color(hex: game.theme.backdrop).ignoresSafeArea()
                Image(systemName: "lock.fill").font(.largeTitle)
            }
        }
        .sheet(item: $sheet) { item in
            NavigationStack {
                Group {
                    switch item {
                    case .themes: ThemeStudio(game: game)
                    case .guide: Guide(l: l)
                    case .history: History(game: game)
                    }
                }
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button(l("Done", "تم")) { sheet = nil }
                    }
                }
            }
            .presentationBackground(.thickMaterial)
        }
        .alert(l("Dachess", "Dachess"), isPresented: Binding(
            get: { game.problem != nil }, set: { if !$0 { game.problem = nil } }
        )) { Button(l("OK", "حسنًا")) { game.problem = nil } }
        message: { Text(game.problem ?? "") }
        .confirmationDialog(l("Leave this match?", "مغادرة المباراة؟"), isPresented: $confirm) {
            Button(l("Leave match", "مغادرة المباراة"), role: .destructive) { game.home() }
        }
    }

    private var backdrop: some View {
        ZStack {
            Color(hex: game.theme.backdrop)
            RadialGradient(colors: [Color(hex: game.theme.accent).opacity(0.32), .clear],
                           center: .topLeading, startRadius: 1, endRadius: 430)
            RadialGradient(colors: [Color(hex: game.theme.dark).opacity(0.65), .clear],
                           center: .bottomTrailing, startRadius: 2, endRadius: 480)
        }.ignoresSafeArea()
    }

    private var header: some View {
        HStack(spacing: 14) {
            if game.match != nil && !game.waiting {
                Button { confirm = true } label: { Image(systemName: "chevron.backward") }
                    .accessibilityLabel(l("Leave", "مغادرة"))
            }
            Text("Dachess").font(.system(.title2, design: .rounded, weight: .black))
            Spacer()
            Button { game.setLanguage() } label: { Text(game.arabic ? "EN" : "ع").bold() }
            Button { sheet = .themes } label: { Image(systemName: "paintpalette") }
                .accessibilityLabel(l("Themes", "المظاهر"))
            Button { sheet = .guide } label: { Image(systemName: "book") }
                .accessibilityLabel(l("Guide", "الدليل"))
        }
        .font(.title3).buttonStyle(.plain).frame(minHeight: 44)
        .padding(.horizontal, 20)
    }
}
