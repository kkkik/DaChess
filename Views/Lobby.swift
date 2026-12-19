import SwiftUI

private enum SetupPage: String, Identifiable {
    case profile, bot, time, rules, position, network
    var id: String { rawValue }
    func title(_ l: Language) -> String {
        switch self {
        case .profile: return l("Player", "اللاعب")
        case .bot: return l("Choose a rival", "اختر منافسًا")
        case .time: return l("Time control", "وقت اللعب")
        case .rules: return l("House rules", "قواعد المباراة")
        case .position: return l("Opening", "البداية")
        case .network: return l("Match server", "خادم اللعب")
        }
    }
}

private struct Format: Identifiable {
    var en: String
    var ar: String
    var icon: String
    var rules: Rules
    var id: String { en }
    init(_ en: String, _ ar: String, _ icon: String, _ rules: Rules) {
        self.en = en; self.ar = ar; self.icon = icon; self.rules = rules
    }
    static let list = [
        Format("Classic", "كلاسيكي", "crown.fill", Rules()),
        Format("Fusion", "الدمج", "square.stack.3d.up.fill", Rules(fusion: true)),
        Format("Full Chaos", "فوضى شاملة", "flame.fill", .chaos),
        Format("Blindfold", "الضباب", "cloud.fog.fill", Rules(fog: true)),
        Format("Mirage", "سراب", "eye.slash.fill", Rules(fog: true, ghosts: true)),
        Format("Last stand", "الصمود", "bolt.fill", Rules(entropy: true, cooldown: true)),
        Format("Uprising", "التمرّد", "flag.fill", Rules(rebels: true)),
        Format("Alchemy", "الخيمياء", "sparkles", Rules(fusion: true, entropy: true)),
        Format("Endurance", "التحمّل", "hourglass", Rules(cooldown: true))
    ]
}

@MainActor
struct Lobby: View {
    @Bindable var game: GameModel
    @State private var replace = false
    @State private var page: SetupPage?
    @State private var custom = false
    @Namespace private var tab
    var l: Language { game.lang }
    var rating: Rating { game.local.rating }
    var accent: Color { Color(hex: game.theme.accent) }

    var body: some View {
        ScrollView {
            VStack(spacing: 15) {
                profile
                hero
                modes
                if game.mode == .bot {
                    rivals
                }
                variants
                settings
            }
            .animation(.snappy(duration: 0.28), value: game.mode)
            .frame(maxWidth: 640).padding(.horizontal, 16).padding(.vertical, 6)
            .frame(maxWidth: .infinity)
        }
        .scrollDismissesKeyboard(.interactively)
        .safeAreaInset(edge: .bottom) { launch }
        .confirmationDialog(l("Replace saved game?", "استبدال المباراة المحفوظة؟"),
                            isPresented: $replace, titleVisibility: .visible) {
            Button(l("New game", "مباراة جديدة"), role: .destructive) { game.begin() }
        }
        .sheet(item: $page) { choice in
            NavigationStack {
                ScrollView {
                    VStack(spacing: 18) {
                        switch choice {
                        case .profile: playerEditor
                        case .bot: roster
                        case .network: online
                        case .time: TempoPicker(game: game, custom: $custom)
                        case .rules: formats; rules
                        case .position: position
                        }
                    }.padding(18)
                }
                .scrollDismissesKeyboard(.interactively)
                .navigationTitle(choice.title(l)).navigationBarTitleDisplayMode(.inline)
                .toolbar {
                    ToolbarItem(placement: .confirmationAction) {
                        Button(l("Done", "تم")) { page = nil }
                    }
                }
            }
            .presentationDetents([.medium, .large]).presentationDragIndicator(.visible)
            .presentationBackground(.ultraThinMaterial)
        }
    }

    private var profile: some View {
        Button { page = .profile } label: {
            HStack(spacing: 11) {
                Portrait(index: game.avatar, size: 43)
                VStack(alignment: .leading, spacing: 2) {
                    HStack(spacing: 6) {
                        Text(game.name.isEmpty ? l("Choose a nickname", "اختر اسم العرض") : game.name)
                            .lineLimit(1).font(.headline)
                        Image(systemName: "pencil").font(.caption).foregroundStyle(.secondary)
                    }
                    Text("\(rating.games) " + l("games", "مباراة") + "   ·   \(rating.wins) " + l("wins", "فوز"))
                        .font(.caption).foregroundStyle(.secondary)
                }
                Spacer()
                Label("\(rating.elo) Elo", systemImage: "trophy.fill")
                    .font(.system(.footnote, design: .rounded, weight: .bold))
                    .foregroundStyle(Color(hex: "FFDA88")).padding(10)
                    .background(.yellow.opacity(0.1), in: Capsule())
            }
        }.buttonStyle(.plain)
    }

    private var playerEditor: some View {
        VStack(alignment: .leading, spacing: 16) {
            TextField(l("Display name", "اسم العرض"), text: $game.name)
                .textFieldStyle(.roundedBorder).autocorrectionDisabled()
                .onChange(of: game.name) { _, value in
                    if value.count > 20 { game.name = String(value.prefix(20)) }
                }
            Text(l("Nickname only · No account. Use 1–20 letters or digits, spaces, _ or -.",
                   "اسم مستعار فقط • بلا حساب. استخدم ١–٢٠ حرفًا أو رقمًا أو مسافة أو _ أو -."))
                .font(.caption).foregroundStyle(Alias.valid(game.name) ? Color.secondary : .orange)
            LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 4), spacing: 15) {
                ForEach(0..<16, id: \.self) { index in
                    Button { game.avatar = index } label: {
                        Portrait(index: index, size: 57).padding(3)
                            .overlay(Circle().stroke(accent.opacity(game.avatar == index ? 1 : 0), lineWidth: 2))
                    }.accessibilityLabel(l("Avatar ", "صورة ") + String(index + 1))
                }
            }
        }
    }

    private var hero: some View {
        ZStack(alignment: .leading) {
            Color(hex: "110D29")
            Image(uiImage: ArtAssets.knight).resizable().scaledToFit().scaleEffect(x: l.ar ? -1 : 1, y: 1)
                .mask(LinearGradient(colors: [.clear, .black, .black], startPoint: .leading, endPoint: .center))
                .frame(maxWidth: .infinity, alignment: .trailing)
            VStack(alignment: .leading, spacing: 7) {
                Text("D A   C H E S S").font(.system(size: 10, weight: .heavy)).foregroundStyle(Color(hex: "C2AEFF"))
                Text(game.variant.title(l)).font(.system(size: 28, weight: .bold))
                    .lineLimit(1).minimumScaleFactor(0.65).frame(maxWidth: 180, alignment: .leading)
                if let saved = game.local.game {
                    Button { game.resume() } label: {
                        Label(l("Resume", "متابعة") + " · " + saved.match.position.kind.title(l), systemImage: "play.fill")
                    }.font(.footnote.bold()).padding(10).frosted(16)
                } else {
                    Button {
                        game.choose(.catalog)
                        game.startMode = .daily
                        if game.mode == .online { game.mode = .bot }
                        page = .position
                    } label: {
                        Label(l("Daily", "اليومية") + "  \u{2066}#\(Start.daily())\u{2069}", systemImage: "calendar")
                            .font(.footnote.bold()).padding(10).frosted(16)
                    }
                }
            }.padding(.horizontal, 19)
        }
        .frame(height: 124)
        .clipShape(RoundedRectangle(cornerRadius: 25))
        .overlay(RoundedRectangle(cornerRadius: 25).stroke(.white.opacity(0.16)))
        .buttonStyle(.plain)
    }

    private var modes: some View {
        HStack(spacing: 2) {
            mode(.bot, "cpu", l("Bots", "بوتات"))
            mode(.local, "person.2.fill", l("Local", "محلي"))
            mode(.online, "globe", l("Online", "أونلاين"))
        }.padding(5).frosted(22)
    }

    private func mode(_ mode: Mode, _ icon: String, _ title: String) -> some View {
        Button {
            withAnimation(.spring(duration: 0.32)) { game.mode = mode }
        } label: {
            Label(title, systemImage: icon).font(.subheadline.bold()).lineLimit(1).minimumScaleFactor(0.7)
                .frame(maxWidth: .infinity, minHeight: 40)
                .foregroundStyle(game.mode == mode ? Color.black : .white)
                .background {
                    if game.mode == mode {
                        Capsule().fill(accent.gradient).matchedGeometryEffect(id: "mode", in: tab)
                    }
                }.contentShape(Rectangle())
        }.buttonStyle(.plain)
    }

    private var rivals: some View {
        VStack(spacing: 10) {
            HStack {
                Text(l("Opponent", "المنافس")).font(.headline)
                Spacer()
                Button { page = .bot } label: {
                    Label(l("Difficulty", "الصعوبة"), systemImage: "slider.horizontal.3")
                        .font(.subheadline.weight(.medium))
                }
            }
            HStack(spacing: 6) {
                ForEach(Bot.roster) { bot in
                    let chosen = game.bot == bot
                    Button {
                        game.bot = bot
                    } label: {
                        VStack(spacing: 6) {
                            Portrait(index: bot.portrait, size: 54, master: true).padding(3)
                                .overlay(Circle().stroke(chosen ? accent : .clear, lineWidth: 2))
                            Text(l(bot.name, bot.arabic).components(separatedBy: " ").first ?? bot.name)
                                .font(.subheadline.weight(.medium)).lineLimit(1)
                                .minimumScaleFactor(0.7).foregroundStyle(chosen ? accent : .white)
                        }.frame(maxWidth: .infinity)
                    }.buttonStyle(.plain).accessibilityLabel(l(bot.name, bot.arabic))
                }
            }
        }
    }

    private var variants: some View {
        HStack(spacing: 8) {
            ForEach(GameKind.allCases, id: \.self) { kind in
                let active = game.variant == kind
                Button {
                    game.choose(kind)
                } label: {
                    VStack(spacing: 7) {
                        Image(systemName: kind == .standard ? "crown" : kind == .intelligence ? "brain.head.profile" : "shuffle")
                            .font(.system(size: 20, weight: .medium))
                        Text(kind.title(l)).font(.subheadline.weight(.semibold))
                            .lineLimit(1).minimumScaleFactor(0.68)
                    }
                    .frame(maxWidth: .infinity, minHeight: 70)
                    .foregroundStyle(active ? accent : .white.opacity(0.84))
                    .background(active ? accent.opacity(0.12) : .white.opacity(0.06), in: RoundedRectangle(cornerRadius: 17))
                    .overlay(RoundedRectangle(cornerRadius: 17).stroke(active ? accent.opacity(0.8) : .white.opacity(0.08)))
                }.buttonStyle(.plain)
            }
        }
    }

    private var formats: some View {
        VStack(spacing: 10) {
            HStack {
                Text(l("Game mode", "نمط اللعب")).font(.headline)
                Spacer()

            }
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(Format.list) { format in
                        let active = game.rules == format.rules
                        Button { game.rules = format.rules; if game.variant == .intelligence { game.rules.fusion = true } } label: {
                            Label(l(format.en, format.ar), systemImage: format.icon)
                                .font(.subheadline.bold()).padding(.horizontal, 14).frame(height: 42)
                                .foregroundStyle(active ? Color.black : .white)
                                .background(active ? accent : .white.opacity(0.09), in: Capsule())
                        }.buttonStyle(.plain)
                    }
                }
            }
        }
    }

    private var settings: some View {
        VStack(spacing: 12) {
            if game.variant == .intelligence {
                Text(l("16 pawns, two chancellors and a queen. Fuse two pawns into a knight or bishop.",
                       "١٦ بيدقًا ووزيران وملكة. ادمج بيدقين لصنع فيل أو حصان."))
                    .font(.subheadline).frame(maxWidth: .infinity, alignment: .leading)
                Divider()
            }
            if game.mode == .online {
                row(.network, "network", OnlineClient.endpoint(game.server)?.host ?? l("Configure", "إعداد"))
                Text(l("Your name and moves are shared with the server and opponent.",
                       "اسم العرض والنقلات تُشارَك مع الخادم والمنافس.")).font(.caption).foregroundStyle(.secondary)
            } else {
                if game.variant == .catalog {
                    row(.position, "square.grid.3x3", opening)
                    Divider()
                }
                let selected = Format.list.first { $0.rules == game.rules }
                row(.rules, "slider.horizontal.3", selected.map { l($0.en, $0.ar) } ?? l("Custom", "مخصص"))
                if game.mode == .local {
                    Divider()
                    Toggle(l("Practice · allow undo", "تدريب • السماح بالتراجع"), isOn: $game.practice)
                }
            }
        }.panel()
    }

    private var opening: String {
        switch game.startMode {
        case .standard, .intelligence: return game.variant.title(l)
        case .random: return l("Random", "عشوائي")
        case .daily: return l("Daily", "يومي") + " #\(Start.daily())"
        case .number: return "#" + game.number
        }
    }

    private func row(_ choice: SetupPage, _ icon: String, _ value: String) -> some View {
        Button { page = choice } label: {
            HStack {
                Label(choice.title(l), systemImage: icon)
                Spacer()
                Text(value).font(.subheadline.bold()).foregroundStyle(.tint).lineLimit(1)
                Image(systemName: "chevron.forward").font(.caption.bold()).foregroundStyle(.secondary)
            }.frame(minHeight: 34).contentShape(Rectangle())
        }.buttonStyle(.plain)
    }

    private var launch: some View {
        HStack(spacing: 10) {
            Button { page = .time } label: {
                VStack(spacing: 2) {
                    Image(systemName: "timer")
                    Text(game.tempo.label).font(.caption.bold().monospacedDigit())
                }.frame(minWidth: 75, minHeight: 55).frosted(20)
            }.buttonStyle(.plain)
            Button {
                if !Alias.valid(game.name) { page = .profile }
                else if game.mode == .online && !game.ready { page = .network }
                else if !(200...2600).contains(game.strength) && game.mode == .bot { page = .bot }
                else if !game.ready { page = .position }
                else if game.mode != .online, game.local.game != nil { replace = true }
                else { game.begin() }
            } label: {
                Label(game.mode == .online ? l("Find player", "ابحث عن لاعب") : l("Play now", "العب الآن"),
                      systemImage: "play.fill")
            }.buttonStyle(MainButton())
        }
        .frame(maxWidth: 640).padding(.horizontal, 16).padding(.vertical, 8)
        .background(.ultraThinMaterial)
    }

    private var roster: some View {
        VStack(alignment: .leading, spacing: 12) {
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 10) {
                    ForEach(Bot.roster) { bot in
                        Button {
                            game.bot = bot
                        } label: {
                            VStack(spacing: 5) {
                                Portrait(index: bot.portrait, size: 66, master: true)
                                Text(l(bot.name, bot.arabic)).font(.caption.bold()).lineLimit(1)
                                Text(bot.style(l)).font(.caption).foregroundStyle(.secondary)
                            }
                            .frame(minWidth: 78).padding(8)
                            .background(.white.opacity(game.bot == bot ? 0.15 : 0.04), in: RoundedRectangle(cornerRadius: 18))
                            .overlay(RoundedRectangle(cornerRadius: 18)
                                .stroke(Color(hex: game.theme.accent).opacity(game.bot == bot ? 1 : 0), lineWidth: 2))
                        }.buttonStyle(.plain)
                    }
                }.padding(2)
            }
            Text(l(game.bot.name, game.bot.arabic)).font(.headline)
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
            Text(l("Simulated playing styles. Difficulty 200–2600 is independent of each player’s real rating.",
                   "أساليب لعب محاكاة. اختر صعوبة من ٢٠٠ إلى ٢٦٠٠ بمعزل عن التقييم الحقيقي لكل لاعب."))
                .font(.caption).foregroundStyle(.secondary)
        }
    }

    private var online: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(l("Quick match · Unrated", "مباراة سريعة • بلا تقييم")).font(.headline)
            Text(l("Choose the same variant and clock as your opponent. A trusted server and another guest are required. Your display name and moves are shared with both.",
                   "اختر نفس النمط والوقت لدى خصمك. يلزم خادم موثوق ولاعب آخر. سيشاهد كلاهما اسم العرض ونقلاتك."))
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
                        Chessman(kind: kind ?? .pawn, side: .white, theme: game.theme, size: 29).opacity(kind == nil ? 0 : 1)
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
                Button(l("Reset", "مسح")) { game.rules = Rules(fusion: game.variant == .intelligence) }
                Button(l("Full Chaos", "فوضى شاملة")) { game.rules = .chaos }.buttonStyle(.bordered)
            }
            Toggle(l("Piece fusion", "دمج القطع"), isOn: $game.rules.fusion).disabled(game.variant == .intelligence)
            Toggle(l("Entropy", "انهيار المربعات"), isOn: $game.rules.entropy)
            Toggle(l("Rebel pieces", "تمرّد القطع"), isOn: $game.rules.rebels)
            Toggle(l("Fog of war", "ضباب الحرب"), isOn: $game.rules.fog)
            Toggle(l("Ghost pieces", "القطع الوهمية"), isOn: $game.rules.ghosts)
            Toggle(l("Cooldown", "الإرهاق"), isOn: $game.rules.cooldown)
        }.panel()
    }
}

@MainActor
private struct TempoPicker: View {
    @Bindable var game: GameModel
    @Binding var custom: Bool
    var l: Language { game.lang }

    var body: some View {
        VStack(spacing: 18) {
            LazyVGrid(columns: Array(repeating: GridItem(.flexible()), count: 3), spacing: 10) {
                ForEach(Tempo.presets, id: \.self) { control in
                    let active = !custom && game.tempo == control
                    Button {
                        custom = false
                        game.tempo = control
                    } label: {
                        VStack(spacing: 4) {
                            Text(control.label).font(.title3.bold().monospacedDigit())
                            Text(category(control.seconds)).font(.caption2.bold())
                        }
                        .frame(maxWidth: .infinity, minHeight: 62)
                        .foregroundStyle(active ? Color.black : .white)
                        .background(active ? Color(hex: game.theme.accent) : .white.opacity(0.1),
                                    in: RoundedRectangle(cornerRadius: 17))
                    }.buttonStyle(.plain)
                }
            }
            Button {
                custom = true
                if game.tempo.seconds == 0 { game.tempo.seconds = 300 }
            } label: {
                Label(l("Custom clock", "وقت مخصص"), systemImage: "slider.horizontal.3")
                    .frame(maxWidth: .infinity).padding(13).frosted(18)
            }
            if custom {
                Stepper(value: Binding(get: { game.tempo.seconds / 60 }, set: { minutes in
                    game.tempo.seconds = max(1, minutes * 60 + game.tempo.seconds % 60)
                }), in: 0...180) {
                    Text(l("Minutes", "الدقائق") + "  ·  \(game.tempo.seconds / 60)")
                }
                Stepper(value: Binding(get: { game.tempo.seconds % 60 }, set: { seconds in
                    game.tempo.seconds = max(1, game.tempo.seconds / 60 * 60 + seconds)
                }), in: 0...59) {
                    Text(l("Seconds", "الثواني") + "  ·  \(game.tempo.seconds % 60)")
                }
                Stepper(value: $game.tempo.increment, in: 0...60) {
                    Text(l("Bonus per move", "زيادة لكل نقلة") + "  ·  +\(game.tempo.increment)")
                }
            }
            Text(l("Time per player. In online games both players need the same clock.",
                   "المدة لكل لاعب. في الأونلاين يجب أن يتطابق الوقت لدى اللاعبين."))
                .font(.footnote).foregroundStyle(.secondary)
        }
    }

    private func category(_ seconds: Int) -> String {
        switch seconds {
        case 0: return l("Untimed", "بلا وقت")
        case 1...30: return l("Hyperbullet", "خاطف جدًا")
        case 31...120: return l("Bullet", "خاطف")
        case 121...599: return l("Blitz", "برق")
        default: return l("Rapid", "سريع")
        }
    }
}
