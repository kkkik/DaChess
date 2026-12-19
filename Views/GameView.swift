import SwiftUI

@MainActor
struct GameView: View {
    @Bindable var game: GameModel
    @Binding var sheet: Sheet?
    var l: Language { game.lang }

    var body: some View {
        if let match = game.match {
            GeometryReader { geo in
                let wide = geo.size.width > geo.size.height * 1.15
                let side = wide ? min(geo.size.width * 0.58, geo.size.height - 12)
                    : min(geo.size.width - 20, max(275, geo.size.height - 212))
                let p = match.position
                if wide {
                    HStack {
                        BoardView(game: game, p: p, size: max(1, side))
                        ScrollView {
                            status(p)
                            controls(match)
                        }
                    }.padding(.horizontal, 8).frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    VStack(spacing: 10) {
                        status(p)
                        BoardView(game: game, p: p, size: side)
                        ScrollView { controls(match) }
                    }
                    .padding(.horizontal, 10).frame(maxWidth: .infinity, maxHeight: .infinity)
                }
            }
            .confirmationDialog(l("Promote to", "ترقية إلى"), isPresented: Binding(
                get: { !game.promotions.isEmpty },
                set: { if !$0 { game.promotions = [] } }
            ), titleVisibility: .visible) {
                ForEach(game.promotions, id: \.self) { move in
                    if let kind = move.promotion {
                        Button(l.piece(kind)) { game.submit(move) }
                    }
                }
            }
        }
    }

    private func status(_ p: Position) -> some View {
        let opponent = game.mode == .online ? game.opponent : l(game.bot.name, game.bot.arabic)
        return VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(verbatim: "Chess1048  #\(p.id)").font(.subheadline.bold()).foregroundStyle(.tint)
                Spacer()
                if game.mode != .local {
                    Text(game.name + "  ·  " + opponent).font(.caption).lineLimit(1).minimumScaleFactor(0.7)
                } else {
                    Text(l("Local", "محلي")).font(.caption)
                }
            }
            if game.mode == .online {
                Text(l("You play ", "أنت تلعب بـ") + l.side(game.mySide)).font(.caption)
            }
            HStack {
                Circle().fill(p.turn == .white ? Color.white : Color.black)
                    .frame(width: 14, height: 14).overlay(Circle().stroke(.white.opacity(0.55)))
                if game.disconnected {
                    Text(l("Player left", "غادر اللاعب"))
                } else if game.result != .playing {
                    Text(l.result(game.result))
                } else {
                    Text(l.side(p.turn) + l(" to move", " يلعب"))
                    if p.inCheck(p.turn) { Text(l("Check", "كش")).foregroundStyle(.orange) }
                }
                Spacer()
                if game.busy { ProgressView() }
                if let delta = game.delta {
                    Text((delta >= 0 ? "+" : "") + "\(delta) Elo").font(.caption.bold())
                }
            }.font(.headline)
        }.padding(12).frosted(18)
    }

    private func controls(_ match: Match) -> some View {
        let p = match.position
        return VStack(spacing: 10) {
            HStack {
                if match.practice {
                    Button { game.undo() } label: {
                        Label(l("Undo", "تراجع"), systemImage: "arrow.uturn.backward")
                    }.disabled(!match.canUndo)
                }
                if p.rules.ghosts {
                    Button {
                        game.ghostMode.toggle()
                        game.selected = nil
                    } label: {
                        Label(game.ghostMode ? l("Cancel", "إلغاء") : l("Ghost", "وهم"), systemImage: "eye.slash")
                    }.disabled(!game.interactive || !p.ghostReady)
                }
                Button { sheet = .history } label: {
                    Label(l("Log", "السجل"), systemImage: "list.bullet")
                }.disabled(p.rules.fog && game.result == .playing)
            }.buttonStyle(.bordered).font(.subheadline)
            if game.result != .playing || game.disconnected {
                Button(l("Back to setup", "إعداد مباراة")) { game.home() }.buttonStyle(MainButton())
            } else if game.ghostMode {
                Text(l("Choose a non-king piece, then an empty marked square.",
                       "اختر قطعة غير الملك ثم مربعًا فارغًا محددًا.")).foregroundStyle(.tint)
            } else if let s = game.selected, let piece = p.board[s] {
                selection(piece, position: p)
            } else if p.rules.fog {
                Label(l("Fog active · log hidden", "الضباب نشط • السجل مخفي"), systemImage: "cloud.fog")
            } else if let record = match.records.last {
                Text(record.notation).monospaced().environment(\.layoutDirection, .leftToRight)
            } else {
                Text(l("Tap or drag a piece · Castle by selecting the rook after the king.",
                       "اضغط أو اسحب قطعة • للتبييت اختر الملك ثم الرخ."))
            }
        }.font(.subheadline).multilineTextAlignment(.center)
            .frame(maxWidth: .infinity).padding(.vertical, 4)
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
