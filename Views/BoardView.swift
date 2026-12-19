import SwiftUI

private struct Occupant: Identifiable {
    let square: Int
    let piece: Piece
    let ghost: Bool
    var id: Int { piece.id }
}

@MainActor
struct BoardView: View {
    @Bindable var game: GameModel
    let p: Position
    let size: CGFloat
    var reviewMove: Move? = nil
    @State private var dragging: Int?
    @State private var translation: CGSize = .zero
    @Environment(\.accessibilityReduceMotion) private var reduce
    var cell: CGFloat { size / 8 }
    var flipped: Bool { game.boardSide == .black }
    var l: Language { game.lang }
    var accent: Color { Color(hex: game.theme.accent) }

    private func square(_ index: Int) -> Int {
        flipped ? index ^ 7 : index ^ 56
    }

    private func point(_ s: Int) -> CGPoint {
        let index = square(s)
        return CGPoint(x: (CGFloat(index % 8) + 0.5) * cell, y: (CGFloat(index / 8) + 0.5) * cell)
    }

    private func hit(_ location: CGPoint) -> Int? {
        guard cell > 0, location.x >= 0, location.y >= 0, location.x < size, location.y < size else { return nil }
        return square(Int(location.y / cell) * 8 + Int(location.x / cell))
    }

    private func occupants(_ visible: Set<Int>) -> [Occupant] {
        var items: [Occupant] = []
        for s in p.board.indices where visible.contains(s) {
            if let piece = p.board[s] {
                items.append(Occupant(square: s, piece: piece, ghost: false))
            } else if let g = p.ghosts.first(where: { $0.square == s }) {
                let fake = Piece(id: s + 64, kind: g.kind, side: g.side)
                items.append(Occupant(square: s, piece: fake, ghost: g.side == game.viewer))
            }
        }
        return items
    }

    var body: some View {
        let visible = game.result == .playing ? p.visible(to: game.viewer) : Set(p.board.indices)
        let items = occupants(visible)
        let moves = game.targets
        let probes = Set(p.ghosts.filter { g in
            guard let from = game.selected, !game.ghostMode, g.side != game.viewer else { return false }
            return p.control(from).contains(g.square)
        }.map(\.square))
        let checked = p.inCheck(p.turn) ? p.king(p.turn) : nil
        return ZStack {
            ForEach(0..<64, id: \.self) { s in
                let occupant = items.first { $0.square == s }
                let probe = probes.contains(s)
                let hint = moves.first { $0.target == s }
                tile(s, seen: visible.contains(s), target: hint, check: checked == s, probe: probe)
                    .frame(width: cell, height: cell)
                    .accessibilityElement(children: .ignore)
                    .accessibilityLabel(description(s, occupant, visible.contains(s)))
                    .accessibilityAddTraits(.isButton)
                    .accessibilityAction { game.tap(s) }
                    .position(point(s))
            }
            ForEach(items) { item in
                token(item)
                    .scaleEffect(dragging == item.square ? 1.22 : (game.selected == item.square ? 1.08 : 1))
                    .shadow(color: .black.opacity(dragging == item.square ? 0.38 : 0), radius: 8, y: 6)
                    .animation(reduce ? nil : .spring(duration: 0.22, bounce: 0.32), value: game.selected)
                    .transition(reduce ? .opacity : .scale(scale: 0.38).combined(with: .opacity))
                    .position(point(item.square))
                    .offset(dragging == item.square ? translation : .zero)
                    .zIndex(dragging == item.square ? 3 : (item.square == checked ? 2 : 1))
                    .animation(reduce || dragging != nil ? nil : .spring(duration: 0.30, bounce: 0.13), value: item.square)
                    .allowsHitTesting(false).accessibilityHidden(true)
            }
            ForEach(game.dissolved.filter { visible.contains($0) }, id: \.self) { s in
                Dissolve(cell: cell).id("\(s)-\(p.ply)").position(point(s)).zIndex(3)
            }
        }
        .frame(width: size, height: size)
        .animation(reduce ? nil : .easeOut(duration: 0.2), value: p.ply)
        .clipped()
        .shadow(color: .black.opacity(0.24), radius: 20, y: 12)
        .environment(\.layoutDirection, .leftToRight)
        .contentShape(Rectangle())
        .gesture(drag)
    }

    private func description(_ s: Int, _ item: Occupant?, _ seen: Bool) -> String {
        var label = coordinate(s) + " "
        if !seen { return label + l("Hidden", "مخفي") }
        if !p.open(s) { return label + l("Void", "فراغ") }
        if let item {
            label += l.side(item.piece.side) + " " + l.piece(item.piece.kind)
            if item.ghost { label += l(" Illusion", " وهم") }
            if item.piece.tired { label += l(" Cooling", " مرهق") }
            if item.piece.refusing { label += l(" Rebel", " متمرد") }
        }
        if p.rules.entropy { label += " \(p.visits[s])/3" }
        return label
    }

    private var drag: some Gesture {
        DragGesture(minimumDistance: 0)
            .onChanged { event in
                guard game.interactive, let start = hit(event.startLocation),
                      p.board[start]?.side == p.turn, hypot(event.translation.width, event.translation.height) > 5
                else { return }
                if dragging == nil { game.select(start); dragging = start }
                if !game.targets.isEmpty { translation = event.translation }
            }
            .onEnded { event in
                defer { dragging = nil; translation = .zero }
                guard let dest = hit(event.location) else { return }
                if dragging != nil && dest == dragging { return }
                game.tap(dest)
            }
    }

    @ViewBuilder
    private func tile(_ s: Int, seen: Bool, target: Move?, check: Bool, probe: Bool) -> some View {
        let light = (s / 8 + s % 8) % 2 == 1
        let base = Color(hex: light ? game.theme.light : game.theme.dark)
        let highlight = reviewMove ?? game.last
        let last = highlight?.to == s || highlight?.from == s
        ZStack {
            base
            if !seen {
                Color(hex: game.theme.backdrop).opacity(0.93)
                Image(systemName: "cloud.fog.fill").font(.caption).opacity(0.13)
            } else if !p.open(s) {
                Color.black
                Image(systemName: "circle.dotted").foregroundStyle(.gray)
            } else {
                if last && (!p.rules.fog || reviewMove != nil) { Color(hex: "F5FF56").opacity(0.52) }
                if game.selected == s { Color.yellow.opacity(0.33) }
                if check { Color.red.opacity(0.7) }

                if p.visits[s] > 0 {
                    Crack().stroke(.black.opacity(0.6), lineWidth: 1)
                    if p.visits[s] == 2 {
                        Crack().stroke(.red.opacity(0.85), lineWidth: 2).rotationEffect(.degrees(90))
                        Rectangle().strokeBorder(.orange, lineWidth: 1.5)
                    }
                }
                if target != nil || probe {
                    if target?.fusion != nil {
                        Rectangle().fill(accent.opacity(0.6)).shadow(color: accent, radius: 7)
                        Circle().strokeBorder(.white, lineWidth: 3).shadow(color: accent, radius: 5)
                    } else if probe || p.board[s] != nil || target?.castleRook != nil {
                        Circle().strokeBorder(Color.black.opacity(0.42), lineWidth: 4)
                    } else {
                        Circle().fill(Color.black.opacity(0.36)).frame(width: cell * 0.26)
                    }
                }
            }
            if square(s) % 8 == 0 || square(s) / 8 == 7 {
                let coord = coordinate(s)
                Text(square(s) % 8 == 0 ? String(coord.suffix(1)) : "")
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                Text(square(s) / 8 == 7 ? String(coord.prefix(1)) : "")
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
            }
        }
        .font(.system(size: cell * 0.19, weight: .bold))
        .foregroundStyle(light && seen ? Color.black.opacity(0.55) : Color.white.opacity(0.65))
    }

    private func token(_ item: Occupant) -> some View {
        let piece = item.piece
        let rebelling = piece.refusing && game.selected == item.square
        return ZStack {
            if p.rules.rebels {
                Circle().trim(from: 0, to: CGFloat(piece.loyalty) / 100)
                    .stroke(piece.loyalty > 40 ? Color.green.opacity(0.8) : Color.red, lineWidth: 2)
                    .rotationEffect(.degrees(-90))
            }
            Chessman(kind: piece.kind, side: piece.side, theme: game.theme, size: cell * 0.97)
                .id(piece.kind)
                .transition(.scale.combined(with: .opacity))
                .opacity(piece.tired ? 0.82 : 1)
            if reviewMove == nil && piece.kind == .king && game.result != .playing {
                if case .mate(let winner) = game.result {
                    if winner == piece.side {
                        badge("crown.fill", .yellow).offset(x: -cell * 0.32, y: -cell * 0.31)
                    } else {
                        FallingCrown(cell: cell, direction: square(item.square) % 8 == 7 ? -1 : 1)
                    }
                }
            }
            if piece.fused || [.vanguard, .archbishop, .chancellor, .empress].contains(piece.kind) {
                badge(piece.kind.emblem, accent).offset(x: -cell * 0.31, y: cell * 0.29)
            }
            if piece.tired { badge("timer", .cyan).offset(x: cell * 0.30, y: -cell * 0.30) }
            if piece.refusing { badge("exclamationmark", .orange).offset(x: -cell * 0.3, y: -cell * 0.3) }
            if item.ghost { badge("eye.slash", .white).offset(x: cell * 0.30, y: cell * 0.30) }
            if piece.leapWait > 0 {
                Text(String(piece.leapWait)).font(.caption2.bold()).foregroundStyle(.white)
                    .padding(2).background(.black, in: Circle()).offset(x: cell * 0.30, y: cell * 0.27)
            }
        }
        .frame(width: cell * 0.9, height: cell * 0.9)
        .opacity(item.ghost ? 0.65 : 1)
        .help(l.piece(piece.kind) + " · " + l.motion(piece.kind))
        .modifier(Shake(progress: rebelling && !reduce ? CGFloat(game.shake) : 0))
        .animation(.linear(duration: 0.35), value: game.shake)
    }

    private func badge(_ name: String, _ color: Color) -> some View {
        Image(systemName: name).font(.system(size: cell * 0.18, weight: .bold)).foregroundStyle(.black)
            .frame(width: cell * 0.29, height: cell * 0.29).background(color, in: Circle())
    }
}

private struct Shake: GeometryEffect {
    var progress: CGFloat
    var animatableData: CGFloat {
        get { progress }
        set { progress = newValue }
    }
    func effectValue(size: CGSize) -> ProjectionTransform {
        ProjectionTransform(CGAffineTransform(translationX: 4 * sin(progress * .pi * 6), y: 0))
    }
}

private struct Crack: Shape {
    func path(in rect: CGRect) -> Path {
        var p = Path()
        let w = rect.width
        p.move(to: CGPoint(x: 0, y: w * 0.2))
        p.addLine(to: CGPoint(x: w * 0.45, y: w * 0.55))
        p.addLine(to: CGPoint(x: w * 0.35, y: w * 0.7))
        p.addLine(to: CGPoint(x: w * 0.8, y: w))
        p.move(to: CGPoint(x: w * 0.45, y: w * 0.55))
        p.addLine(to: CGPoint(x: w * 0.85, y: w * 0.3))
        return p
    }
}

private struct Dissolve: View {
    let cell: CGFloat
    @State private var expanded = false
    var body: some View {
        ZStack {
            ForEach(0..<14, id: \.self) { i in
                let a = CGFloat(i) * .pi / 7
                Circle().fill(.white).frame(width: 4, height: 4)
                    .offset(x: cos(a) * cell, y: sin(a) * cell)
            }
        }
        .scaleEffect(expanded ? 1 : 0.2).opacity(expanded ? 0 : 1)
        .onAppear { withAnimation(.easeOut(duration: 0.55)) { expanded = true } }
        .allowsHitTesting(false)
    }
}

private struct FallingCrown: View {
    let cell: CGFloat
    let direction: CGFloat
    @State private var dropped = false
    @Environment(\.accessibilityReduceMotion) private var reduce
    var body: some View {
        Image(systemName: "crown.fill")
            .font(.system(size: cell * 0.38, weight: .bold))
            .foregroundStyle(.yellow.gradient)
            .shadow(color: .black.opacity(0.9), radius: 1.5, y: 1)
            .rotationEffect(.degrees(dropped ? Double(direction) * 63 : 0))
            .offset(x: dropped ? cell * 0.47 * direction : 0, y: dropped ? cell * 0.26 : -cell * 0.30)
            .onAppear {
                if reduce { dropped = true }
                else { withAnimation(.spring(duration: 0.72, bounce: 0.32).delay(0.34)) { dropped = true } }
            }
    }
}
