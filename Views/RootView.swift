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
    case themes, guide, history, review, preferences
    var id: String { rawValue }
}

@MainActor
struct RootView: View {
    @Bindable var game: GameModel
    @State private var sheet: Sheet?
    @State private var confirm = false
    #if DEBUG && targetEnvironment(simulator)
    @State private var intro = ProcessInfo.processInfo.environment["DACHESS_PREVIEW"] == nil
    #else
    @State private var intro = true
    #endif
    @Environment(\.accessibilityReduceMotion) private var reduce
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
                    Button(l("Show board", "اعرض الرقعة")) { game.reveal() }
                        .buttonStyle(MainButton()).padding(24)
                    Spacer()
                } else if game.match != nil {
                    GameView(game: game, sheet: $sheet)
                } else {
                    Lobby(game: game)
                }
            }
            .frame(maxWidth: 950)
            if intro {
                OpeningScene(reduce: reduce)
                    .transition(.opacity)
                    .onTapGesture { intro = false }
                    .task {
                        try? await Task.sleep(for: .milliseconds(reduce ? 300 : 1450))
                        withAnimation(.easeOut(duration: 0.36)) { intro = false }
                    }
            }
            if phase != .active && game.match != nil {
                Color(hex: game.theme.backdrop).ignoresSafeArea()
                Image(systemName: "lock.fill").font(.largeTitle)
            }
        }
        .task {
            #if DEBUG && targetEnvironment(simulator)
            if ProcessInfo.processInfo.environment["DACHESS_PREVIEW"]?.hasPrefix("review") == true {
                try? await Task.sleep(for: .seconds(2))
                sheet = .review
            }
            #endif
        }
        .task(id: game.clock?.active) {
            guard game.mode != .online, game.clock != nil else { return }
            while !Task.isCancelled && game.result == .playing {
                game.checkTime()
                try? await Task.sleep(for: .milliseconds(75))
            }
        }
        .onChange(of: game.result) { _, end in
            if end != .playing { sheet = nil; confirm = false }
        }
        .sheet(item: $sheet) { item in
            NavigationStack {
                Group {
                    switch item {
                    case .preferences: Preferences(game: game)
                    case .review:
                        if let match = game.match, game.result != .playing {
                            ReviewScreen(game: game, match: match)
                        }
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
        .alert(l("DaChess", "DaChess"), isPresented: Binding(
            get: { game.problem != nil }, set: { if !$0 { game.problem = nil } }
        )) { Button(l("OK", "حسنًا")) { game.problem = nil } }
        message: { Text(game.problem ?? "") }
        .confirmationDialog(l("Leave this match?", "مغادرة المباراة؟"), isPresented: $confirm) {
            if game.mode != .online {
                Button(l("Save and leave", "حفظ ومغادرة")) { game.home() }
            }
            Button(l("Resign", "انسحاب"), role: .destructive) { game.resign() }
        }
    }

    private var backdrop: some View {
        ZStack {
            Color(hex: game.theme.backdrop)
            RadialGradient(colors: [Color(hex: game.theme.accent).opacity(0.12), .clear],
                           center: .topLeading, startRadius: 1, endRadius: 430)
            RadialGradient(colors: [Color(hex: game.theme.dark).opacity(0.23), .clear],
                           center: .bottomTrailing, startRadius: 2, endRadius: 480)
        }.ignoresSafeArea()
    }

    private var header: some View {
        HStack(spacing: 10) {
            if game.match != nil && !game.waiting {
                Button { if game.result != .playing || game.disconnected { game.home() } else { confirm = true } } label: {
                    Image(systemName: "chevron.backward").frame(width: 42, height: 42).frosted(21)
                }.accessibilityLabel(l("Leave", "مغادرة"))
                Spacer()
            }
            Text("DaChess").font(.system(size: 26, weight: .bold, design: .serif))
                .tracking(-0.8)
            Spacer()
            HStack(spacing: 0) {
                Button { game.setLanguage() } label: {
                    Text(game.arabic ? "EN" : "ع").font(.headline.bold()).frame(width: 44, height: 42)
                }
                Button { sheet = .preferences } label: {
                    Image(systemName: "gearshape").frame(width: 40, height: 42)
                }.accessibilityLabel(l("Settings", "الإعدادات"))
                if game.match == nil || game.pass {
                    Button { sheet = .themes } label: {
                        Image(systemName: "paintpalette.fill").frame(width: 44, height: 42)
                    }.accessibilityLabel(l("Themes", "المظاهر"))
                    Button { sheet = .guide } label: {
                        Image(systemName: "book.fill").frame(width: 44, height: 42)
                    }.accessibilityLabel(l("Guide", "الدليل"))
                }
            }.frosted(23)
        }
        .buttonStyle(.plain).frame(minHeight: 44)
        .padding(.horizontal, 16)
    }
}

private struct OpeningScene: View {
    let reduce: Bool
    @State private var ready = false

    var body: some View {
        ZStack {
            Color(hex: "040216").ignoresSafeArea()
            VStack(spacing: 8) {
                Image(uiImage: ArtAssets.knight).resizable().scaledToFit()
                    .frame(maxWidth: 310, maxHeight: 310)
                    .mask(RadialGradient(colors: [.black, .black, .clear], center: .center,
                                         startRadius: 75, endRadius: 159))
                    .scaleEffect(ready || reduce ? 1 : 0.78)
                    .offset(y: ready || reduce ? 0 : 28)
                Text("DaChess").font(.system(size: 48, weight: .bold, design: .serif))
                    .tracking(-1.7)
                Text("C H E S S   1 0 4 8").font(.caption.bold()).foregroundStyle(Color(hex: "B39CFF"))
            }
            .opacity(ready || reduce ? 1 : 0)
            .onAppear { withAnimation(.spring(duration: 0.75, bounce: 0.13)) { ready = true } }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}
