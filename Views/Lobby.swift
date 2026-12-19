import SwiftUI

@MainActor
struct Lobby: View {
    @Bindable var game: GameModel
    @State private var replace = false
    var l: Language { game.lang }
    var rating: Rating { game.local.rating }

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                profile
                VStack(alignment: .leading, spacing: 14) {
                    Picker(l("Opponent", "المنافس"), selection: $game.mode) {
                        Text(l("Bots", "بوتات")).tag(Mode.bot)
                        Text(l("Local", "محلي")).tag(Mode.local)
                        Text(l("Online", "أونلاين")).tag(Mode.online)
                    }.pickerStyle(.segmented)
                    switch game.mode {
                    case .bot: roster
                    case .local: Toggle(l("Practice · allow undo", "تدريب • السماح بالتراجع"), isOn: $game.practice)
                    case .online: online
                    }
                }.panel()
                if game.mode != .online {
                    position
                    rules
                }
            }
            .frame(maxWidth: 620).padding(.horizontal, 16).padding(.vertical, 6)
            .frame(maxWidth: .infinity)
        }
        .scrollDismissesKeyboard(.interactively)
        .safeAreaInset(edge: .bottom) {
            Button {
                if game.mode != .online, game.local.game != nil { replace = true }
                else { game.begin() }
            } label: {
                Label(game.mode == .online ? l("Find player", "ابحث عن لاعب") : l("Play", "ابدأ اللعبة"),
                      systemImage: "play.fill")
            }
            .buttonStyle(MainButton()).disabled(!game.ready).opacity(game.ready ? 1 : 0.45)
            .frame(maxWidth: 620).padding(.horizontal, 18).padding(.vertical, 6)
            .background(.ultraThinMaterial)
        }
        .confirmationDialog(l("Replace saved game?", "استبدال المباراة المحفوظة؟"),
                            isPresented: $replace, titleVisibility: .visible) {
            Button(l("New game", "مباراة جديدة"), role: .destructive) { game.begin() }
        }
    }

    private var profile: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack {
                VStack(alignment: .leading, spacing: 3) {
                    Text("CHESS 1048").tracking(3).font(.caption.bold()).foregroundStyle(.tint)
                    Text("\(rating.elo) Elo").font(.system(.largeTitle, design: .rounded, weight: .bold))
                    Text("\(rating.games) " + l("games", "مباراة") + "  ·  \(rating.wins) " + l("wins", "فوز"))
                        .font(.subheadline).foregroundStyle(.secondary)
                }
                Spacer()
                Text("♞").font(.system(size: 78)).foregroundStyle(.tint)
                    .rotationEffect(.degrees(-10)).shadow(color: Color(hex: game.theme.accent).opacity(0.4), radius: 16)
                    .accessibilityHidden(true)
            }
            TextField(l("Display name", "اسم العرض"), text: $game.name)
                .textFieldStyle(.roundedBorder).autocorrectionDisabled()
                .onChange(of: game.name) { _, value in
                    if value.count > 20 { game.name = String(value.prefix(20)) }
                }
            Text(l("Nickname only · No account. Use 1–20 letters or digits, spaces, _ or -.",
                   "اسم مستعار فقط • بلا حساب. استخدم ١–٢٠ حرفًا أو رقمًا أو مسافة أو _ أو -."))
                .font(.caption).foregroundStyle(.secondary)
            if let saved = game.local.game {
                Button { game.resume() } label: {
                    Label(l("Resume", "متابعة") + "  #\(saved.match.position.id)", systemImage: "arrow.clockwise")
                }.buttonStyle(.bordered)
            }
        }.panel()
    }

    private var roster: some View {
        VStack(alignment: .leading, spacing: 12) {
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 10) {
                    ForEach(Bot.roster) { bot in
                        Button {
                            game.bot = bot
                            game.strength = bot.elo
                        } label: {
                            VStack(spacing: 5) {
                                Text(bot.icon).font(.largeTitle)
                                Text(l(bot.name, bot.arabic)).font(.caption.bold()).lineLimit(1)
                                Text(String(bot.elo)).font(.caption.monospacedDigit()).foregroundStyle(.secondary)
                            }
                            .frame(minWidth: 78).padding(8)
                            .background(.white.opacity(game.bot == bot ? 0.15 : 0.04), in: RoundedRectangle(cornerRadius: 18))
                            .overlay(RoundedRectangle(cornerRadius: 18)
                                .stroke(Color(hex: game.theme.accent).opacity(game.bot == bot ? 1 : 0), lineWidth: 2))
                        }.buttonStyle(.plain)
                    }
                }.padding(2)
            }
            Text(game.bot.icon + "  " + l(game.bot.name, game.bot.arabic)).font(.headline)
            Stepper(value: $game.strength, in: 200...2600) {
                HStack {
                    Text("Elo").bold()
                    TextField("200–2600", value: $game.strength, format: .number.grouping(.never))
                        .textFieldStyle(.roundedBorder).keyboardType(.numberPad)
                        .monospacedDigit().frame(maxWidth: 95)
                }
            }
            Slider(value: Binding(get: { Double(min(2600, max(200, game.strength))) }, set: { game.strength = Int($0) }),
                   in: 200...2600, step: 1)
            Text(l("200–2600 · Estimated strength. Completed bot games update your local Elo.",
                   "٢٠٠–٢٦٠٠ • قوة تقريبية. يتحدث تقييمك المحلي بعد إنهاء مباراة ضد بوت."))
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private var online: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(l("Quick match · Unrated", "مباراة سريعة • بلا تقييم")).font(.headline)
            Text(l("Random Chess1048, no extras. A trusted server and another guest are required. Your display name and moves are shared with both.",
                   "وضعية عشوائية بلا إضافات. يلزم خادم موثوق ولاعب آخر. سيشاهد كلاهما اسم العرض ونقلاتك."))
                .font(.subheadline)
            TextField("https://…/match", text: $game.server)
                .textInputAutocapitalization(.never).autocorrectionDisabled()
                .keyboardType(.URL).textFieldStyle(.roundedBorder).environment(\.layoutDirection, .leftToRight)
                .accessibilityLabel(l("Match server URL", "رابط خادم المطابقة"))
        }
    }

    private var position: some View {
        VStack(alignment: .leading, spacing: 12) {
            Label(l("Starting position", "وضعية البداية"), systemImage: "square.grid.3x3").font(.headline)
            Picker("Chess1048", selection: $game.startMode) {
                Text(l("Random", "عشوائي")).tag(StartMode.random)
                Text(l("Daily", "يومي")).tag(StartMode.daily)
                Text(l("By ID", "بالرقم")).tag(StartMode.number)
            }.pickerStyle(.segmented)
            if game.startMode == .number {
                TextField("0–1047", text: $game.number).textFieldStyle(.roundedBorder).keyboardType(.numberPad)
                    .onChange(of: game.number) { _, v in
                        game.number = v.compactMap { $0.wholeNumberValue.map(String.init) }.joined()
                    }
                if game.id == nil { Text("0–1047").foregroundStyle(.orange) }
            }
            if let id = game.startMode == .daily ? Start.daily() : (game.startMode == .number ? game.id : nil) {
                HStack {
                    Text(verbatim: "#\(id)").bold()
                    Spacer()
                    Text(id < 960 ? "Chess960" : l("Tactical", "تكتيكي"))
                }.foregroundStyle(.tint)
                preview(id)
            }
        }.panel()
    }

    private func preview(_ id: Int) -> some View {
        let board = Start.board(id)
        return Grid(horizontalSpacing: 0, verticalSpacing: 0) {
            ForEach(Array((0...3).reversed()), id: \.self) { row in
                GridRow {
                    ForEach(0..<8, id: \.self) { file in
                        let kind = board[row * 8 + file]?.kind
                        let light = (file + row) % 2 == 1
                        Text(verbatim: (kind?.glyph ?? " ") + "\u{FE0E}")
                            .font(.title2).foregroundStyle(.white).shadow(color: .black, radius: 1)
                            .frame(maxWidth: .infinity, minHeight: 27)
                            .background(Color(hex: light ? game.theme.light : game.theme.dark))
                    }
                }
            }
        }
        .environment(\.layoutDirection, .leftToRight)
        .clipShape(RoundedRectangle(cornerRadius: 10))
        .accessibilityLabel(l("White starting formation", "وضعية الأبيض"))
    }

    private var rules: some View {
        VStack(spacing: 12) {
            HStack {
                Text(l("Rules", "القواعد")).font(.headline)
                Spacer()
                Button(l("Reset", "مسح")) { game.rules = Rules() }
                Button(l("Full Chaos", "فوضى شاملة")) { game.rules = .chaos }.buttonStyle(.bordered)
            }
            Toggle(l("Piece fusion", "دمج القطع"), isOn: $game.rules.fusion)
            Toggle(l("Entropy", "انهيار المربعات"), isOn: $game.rules.entropy)
            Toggle(l("Rebel pieces", "تمرّد القطع"), isOn: $game.rules.rebels)
            Toggle(l("Fog of war", "ضباب الحرب"), isOn: $game.rules.fog)
            Toggle(l("Ghost pieces", "القطع الوهمية"), isOn: $game.rules.ghosts)
            Toggle(l("Cooldown", "الإرهاق"), isOn: $game.rules.cooldown)
        }.panel()
    }
}
