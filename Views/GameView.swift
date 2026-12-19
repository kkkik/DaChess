import SwiftUI

@MainActor
struct GameView: View {
    @Bindable var game: GameModel
    @Binding var sheet: Sheet?
    @State private var confirmResign = false
    var l: Language { game.lang }
    var accent: Color { Color(hex: game.theme.accent) }

    var body: some View {
        if let match = game.match {
            GeometryReader { geo in
                let wide = geo.size.width > geo.size.height * 1.12
                let fit = max(1, min(geo.size.width, geo.size.height - (geo.size.height < 615 ? 239 : 290)))
                let compact = geo.size.height < 615
                if wide {
                    HStack(spacing: 8) {
                        BoardView(game: game, p: match.position,
                                  size: min(geo.size.width * 0.56, geo.size.height))
                        ScrollView {
                            strip(match)
                            player(game.boardSide.other, match: match, compact: true)
                            player(game.boardSide, match: match, compact: true)
                            controls(match)
                        }
                    }.frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    VStack(spacing: 0) {
                        strip(match)
                        Spacer(minLength: 0)
                        player(game.boardSide.other, match: match, compact: compact)
                        BoardView(game: game, p: match.position, size: fit)
                        player(game.boardSide, match: match, compact: compact)
                        Spacer(minLength: 0)
                        ScrollView { controls(match) }
                            .frame(height: compact ? 95 : 112)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
            .confirmationDialog(l("Resign this game?", "هل تريد الانسحاب من المباراة؟"), isPresented: $confirmResign, titleVisibility: .visible) {
                Button(l("Resign", "انسحاب"), role: .destructive) { game.resign() }
            }
            .confirmationDialog(game.promotions.first?.fusion == nil ? l("Promote to", "ترقية إلى") : l("Fuse into", "دمج إلى"), isPresented: Binding(
                get: { !game.promotions.isEmpty },
                set: { if !$0 { game.promotions = [] } }
            ), titleVisibility: .visible) {
                ForEach(game.promotions, id: \.self) { move in
                    if let kind = move.promotion ?? move.fusion {
                        Button(l.piece(kind)) { game.submit(move) }
                    }
                }
            }
        }
    }

    private func concealed(_ match: Match) -> Bool {
        match.position.rules.fog && game.result == .playing
    }

    private func strip(_ match: Match) -> some View {
        HStack(spacing: 8) {
            Text(verbatim: match.position.kind == .catalog ? "#\(match.position.id)" : match.position.kind.title(l)).font(.caption.bold())
                .foregroundStyle(.tint).padding(.leading, 12)
            if concealed(match) {
                Label(l("Fog active", "الضباب نشط"), systemImage: "cloud.fog").font(.caption)
                Spacer()
            } else if match.records.isEmpty {
                Text(l("White to move", "الأبيض يبدأ")).font(.caption)
                Spacer()
            } else {
                ScrollViewReader { proxy in
                    ScrollView(.horizontal, showsIndicators: false) {
                        LazyHStack(spacing: 8) {
                            ForEach(match.records.indices, id: \.self) { i in
                                let current = i == match.records.count - 1
                                if i.isMultiple(of: 2) {
                                    Text(String(i / 2 + 1) + ".").foregroundStyle(.secondary)
                                }
                                Text(match.records[i].notation)
                                    .foregroundStyle(current ? .white : Color.secondary)
                                    .padding(.horizontal, 5).padding(.vertical, 4)
                                    .background(.white.opacity(current ? 0.14 : 0), in: RoundedRectangle(cornerRadius: 6))
                                    .id(i)
                            }
                        }.font(.system(.footnote, design: .rounded, weight: .semibold)).padding(.trailing, 10)
                    }
                    .environment(\.layoutDirection, .leftToRight)
                    .onChange(of: match.records.count, initial: true) { _, count in
                        proxy.scrollTo(count - 1, anchor: .trailing)
                    }
                }
            }
        }.frame(height: 34).background(.black.opacity(0.32))
    }

    private func player(_ side: Side, match: Match, compact: Bool) -> some View {
        let active = side == match.position.turn && game.result == .playing && !game.disconnected
        let mine = side == game.mySide
        let bot = !mine && game.mode == .bot
        let index = mine ? game.avatar : (bot ? game.bot.portrait : (game.avatar == 15 ? 14 : 15))
        let label = mine ? game.name : (bot ? l(game.bot.name, game.bot.arabic) :
            (game.mode == .local ? l("Player 2", "اللاعب الثاني") : game.opponent))
        let rating = mine ? game.local.rating.elo : game.strength
        return HStack(spacing: 11) {
            Portrait(index: index, size: compact ? 34 : 44, master: bot)
                .padding(2)
                .overlay(Circle().stroke(accent.opacity(active ? 1 : 0), lineWidth: 2))
                .overlay(alignment: .bottomTrailing) {
                    Circle().fill(side == .white ? Color.white : Color.black)
                        .frame(width: 12, height: 12).overlay(Circle().stroke(.gray))
                }
            VStack(alignment: .leading, spacing: 3) {
                HStack(spacing: 6) {
                    Text(label).font(.headline).lineLimit(1).minimumScaleFactor(0.65)
                    if game.mode == .bot && mine {
                        Text(verbatim: "(\(rating))").foregroundStyle(.secondary).font(.caption.bold())
                    }
                    if active && game.busy { ProgressView().controlSize(.mini) }
                }
                if !concealed(match) { tray(side, match) }
            }
            Spacer(minLength: 0)
            ClockFace(clock: game.clock, side: side, active: active, compact: compact, accent: accent)
                .fixedSize()
        }
        .padding(.horizontal, 14)
        .frame(height: compact ? 55 : 72)
    }

    private func tray(_ side: Side, _ match: Match) -> some View {
        let captures = match.records.filter { $0.side == side }.compactMap(\.captured)
            .sorted { $0.value < $1.value }
        let balance = match.position.board.compactMap { $0 }.reduce(0) { sum, piece in
            sum + (piece.side == side ? piece.kind.value : -piece.kind.value)
        }
        return HStack(spacing: 6) {
            if captures.isEmpty {
                Text(l.side(side)).font(.caption2).foregroundStyle(.secondary)
            } else {
                HStack(spacing: captures.count > 9 ? -11 : -7) {
                    ForEach(captures.indices, id: \.self) { i in
                        Chessman(kind: captures[i], side: side.other, theme: game.theme, size: 18)
                            .transition(.scale.combined(with: .opacity))
                    }
                }.padding(.horizontal, 3).background(.white.opacity(0.14), in: Capsule())
            }
            if balance >= 100 { Text("+\(balance / 100)").font(.caption2.bold()).foregroundStyle(.secondary) }
        }.animation(.spring(duration: 0.26), value: captures.count)
    }

    private func controls(_ match: Match) -> some View {
        let p = match.position
        return VStack(spacing: 8) {
            if game.disconnected || game.result != .playing {
                HStack {
                    Text(game.disconnected ? l("Opponent left", "غادر الخصم") : l.result(game.result))
                        .font(.headline)
                    if let delta = game.delta {
                        Text((delta >= 0 ? "+" : "") + "\(delta) Elo").foregroundStyle(.tint).bold()
                    }
                }
                HStack {
                    Button(l("Home", "الرئيسية")) { game.home() }
                    if game.result != .playing && !match.records.isEmpty {
                        Button(l("Review", "التحليل")) { sheet = .review }.buttonStyle(.borderedProminent).foregroundStyle(.black)
                    }
                    if game.mode != .online { Button(l("Rematch", "إعادة اللعب")) { game.rematch() } }
                    if match.canUndo { Button(l("Undo", "تراجع")) { game.undo() } }
                }.buttonStyle(.bordered)
            } else {
                HStack(spacing: 4) {
                    tool("list.bullet", l("History", "السجل")) { sheet = .history }.disabled(concealed(match))
                    if match.practice {
                        tool("arrow.uturn.backward", l("Undo", "تراجع")) { game.undo() }.disabled(!match.canUndo)
                    }
                    if p.rules.ghosts {
                        tool(game.ghostMode ? "xmark" : "eye.slash", l("Ghost", "وهم")) {
                            game.ghostMode.toggle(); game.selected = nil
                        }.disabled(!game.interactive || !p.ghostReady)
                    }
                    tool("arrow.triangle.2.circlepath", l("Flip board", "تدوير الرقعة")) {
                        game.rotated.toggle()
                    }
                    tool("paintpalette", l("Themes", "المظاهر")) { sheet = .themes }
                    tool("flag.fill", l("Resign", "انسحاب")) { confirmResign = true }
                        .foregroundStyle(.orange).disabled(game.wantsResignation)
                }.padding(3).frosted(25)
                if game.wantsResignation { ProgressView() } else if game.ghostMode {
                    Text(l("Choose a piece and an empty marked square.", "اختر قطعة ثم مربعًا فارغًا محددًا."))
                } else if let s = game.selected, let piece = p.board[s] {
                    selection(piece, position: p)
                } else if p.inCheck(p.turn) {
                    Text(l("Check", "كش")).foregroundStyle(.orange).bold()
                } else {
                    Text(l.side(p.turn) + l(" to move", " يلعب")).foregroundStyle(.secondary)
                }
            }
        }
        .padding(.horizontal, 12).padding(.vertical, 4)
        .font(.subheadline).multilineTextAlignment(.center).frame(maxWidth: .infinity)
    }

    private func tool(_ icon: String, _ label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: icon).font(.system(size: 18, weight: .semibold))
                .frame(maxWidth: .infinity, minHeight: 44).contentShape(Rectangle())
        }.accessibilityLabel(label).buttonStyle(.plain)
    }

    private func selection(_ piece: Piece, position: Position) -> some View {
        let merges = game.targets.filter { $0.fusion != nil }
        return VStack(spacing: 6) {
            HStack {
                Text(l.piece(piece.kind)).bold()
                if position.rules.rebels { Text("\(piece.loyalty)%") }
                if piece.refusing { Text(l("Refuses this turn", "يرفض اللعب هذا الدور")) }
                if piece.tired {
                    Text(game.targets.isEmpty ? l("Cooling", "مرهق") : l("Emergency", "دفاع طارئ"))
                }
            }
            if piece.fused { Text(l.motion(piece.kind)).font(.caption) }
            ForEach(merges, id: \.self) { move in
                if let kind = move.fusion {
                    Label("\(coordinate(move.to))  ·  " + l.piece(kind) + "  ·  " + l.motion(kind),
                          systemImage: kind.emblem).font(.caption).foregroundStyle(.tint)
                }
            }
            if game.targets.contains(where: { position.visits[$0.to] == 2 }) {
                Text(l("Warning · An orange landing consumes the piece.",
                       "تحذير • الهبوط على البرتقالي يُسقط القطعة.")).foregroundStyle(.orange).font(.caption)
            }
        }
    }
}

private struct ClockFace: View {
    let clock: DuelClock?
    let side: Side
    let active: Bool
    let compact: Bool
    let accent: Color

    var body: some View {
        TimelineView(.periodic(from: .now, by: active && clock != nil ? 0.1 : 60)) { context in
            let remaining = clock?.left(side, at: context.date)
            let urgent = (remaining ?? 60) < 10
            HStack(spacing: 5) {
                if active { Image(systemName: urgent ? "timer" : "play.fill").font(.caption2) }
                Text(verbatim: remaining.map(DuelClock.format) ?? "∞")
                    .font(.system(size: compact ? 19 : 23, weight: .bold, design: .rounded))
                    .monospacedDigit().contentTransition(.numericText(countsDown: true))
            }
            .environment(\.layoutDirection, .leftToRight)
            .foregroundStyle(active ? Color.black : Color.white.opacity(0.82))
            .frame(minWidth: compact ? 78 : 90, minHeight: compact ? 36 : 45)
            .padding(.horizontal, 5)
            .background(active ? (urgent ? Color(hex: "FF897C") : accent) : .black.opacity(0.42),
                        in: RoundedRectangle(cornerRadius: 13))
            .animation(.easeOut(duration: 0.18), value: active)
        }
    }
}
