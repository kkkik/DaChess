import SwiftUI
import UIKit

enum ArtAssets {
    static let masters = UIImage(named: "Masters", in: .main, compatibleWith: nil) ?? UIImage()
    static let portraits = UIImage(named: "Players", in: .main, compatibleWith: nil) ?? UIImage()
    static let knight = UIImage(named: "Crystal", in: .main, compatibleWith: nil) ?? UIImage()
}

struct Portrait: View {
    let index: Int
    let size: CGFloat

    var master = false
    var body: some View {
        let width = master ? 2 : 4
        Image(uiImage: master ? ArtAssets.masters : ArtAssets.portraits).resizable()
            .frame(width: size * CGFloat(width), height: size * CGFloat(width))
            .offset(x: -CGFloat(index % width) * size, y: -CGFloat(index / width) * size)
            .frame(width: size, height: size, alignment: .topLeading)
            .clipShape(Circle())
            .overlay(Circle().strokeBorder(.white.opacity(0.24), lineWidth: 1))
            .environment(\.layoutDirection, .leftToRight)
            .accessibilityHidden(true)
    }
}

extension Bot {
    var portrait: Int { Self.roster.firstIndex(where: { $0.id == id }) ?? 0 }
}

// Draw directly in a 100-unit coordinate system for crisp board and tray sizes.
struct Chessman: View {
    let kind: Kind
    let side: Side
    let theme: Palette
    let size: CGFloat

    var body: some View {
        Canvas { context, bounds in
            let scale = bounds.width / 100
            context.scaleBy(x: scale, y: scale)
            let white = side == .white
            let style = theme.pieces ?? .classic
            let body = Color(hex: white ? theme.ivory ?? style.colors.0 : theme.obsidian ?? style.colors.1)
            let ink = Color(hex: "0F1018")
            let trim = white ? ink : Color.white.opacity(0.92)
            let shape = Silhouette(kind: kind, angular: style == .crystal)
            let edge = StrokeStyle(lineWidth: 4.2, lineCap: .round, lineJoin: .round)
            if !white {
                context.stroke(shape.body, with: .color(.white.opacity(0.74)),
                               style: StrokeStyle(lineWidth: 7.2, lineJoin: .round))
            }
            context.fill(shape.body, with: .color(body))
            if style != .classic {
                let glint: Double = style == .gold || style == .crystal ? 0.56 : 0.27
                let colors = [Color.black.opacity(0.2), .white.opacity(glint), .clear,
                              .black.opacity(0.2), .white.opacity(0.18)]
                context.fill(shape.body, with: .linearGradient(Gradient(colors: colors),
                    startPoint: CGPoint(x: 10, y: 45), endPoint: CGPoint(x: 88, y: 60)))
                context.drawLayer { layer in
                    layer.clip(to: shape.body)
                    var shine = Path()
                    shine.move(to: CGPoint(x: 12, y: 4))
                    shine.addLine(to: CGPoint(x: 69, y: 4))
                    shine.addLine(to: CGPoint(x: 29, y: 83))
                    shine.closeSubpath()
                    layer.fill(shine, with: .color(.white.opacity(style == .crystal ? 0.3 : 0.09)))
                }
            }
            context.stroke(shape.body, with: .color(ink), style: edge)
            context.stroke(shape.detail, with: .color(trim),
                           style: StrokeStyle(lineWidth: 3.1, lineCap: .round, lineJoin: .round))
            context.fill(shape.marks, with: .color(trim))
        }
        .frame(width: size, height: size)
        .shadow(color: .black.opacity(0.24), radius: size * 0.024, y: size * 0.032)
        .accessibilityHidden(true)
    }
}

private struct Silhouette {
    var body = Path()
    var detail = Path()
    var marks = Path()

    init(kind: Kind, angular: Bool) {
        var p = Path()
        func point(_ x: CGFloat, _ y: CGFloat) -> CGPoint { CGPoint(x: x, y: y) }
        func move(_ x: CGFloat, _ y: CGFloat) { p.move(to: point(x,y)) }
        func line(_ x: CGFloat, _ y: CGFloat) { p.addLine(to: point(x,y)) }
        func curve(_ x: CGFloat, _ y: CGFloat, _ a: CGFloat, _ b: CGFloat, _ c: CGFloat, _ d: CGFloat) {
            if angular {
                let mid = point((a + c) / 2, (b + d) / 2)
                p.addLine(to: mid)
                line(x,y)
            } else {
                p.addCurve(to: point(x,y), control1: point(a,b), control2: point(c,d))
            }
        }
        func rule(_ x: CGFloat, _ y: CGFloat, _ end: CGFloat) {
            detail.move(to: point(x,y))
            detail.addLine(to: point(end,y))
        }
        func dot(_ x: CGFloat, _ y: CGFloat, _ r: CGFloat) -> CGRect {
            CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)
        }
        let pawn = kind == .pawn
        let a: CGFloat = pawn ? 25 : 15
        move(a, 91)
        line(a, 84)
        curve(a + 8, 75, a, 79, a + 4, 76)
        switch kind {
        case .pawn:
            curve(41, 50, 40, 67, 42, 57)
            curve(50, 19, 24, 40, 33, 19)
            curve(59, 50, 67, 19, 76, 40)
            curve(67, 75, 58, 57, 60, 67)
            rule(41,50,59)
        case .knight, .vanguard:
            curve(49, 42, 23, 60, 46, 59)
            line(26,55); line(15,51); line(12,41)
            line(32,20); line(33,8); line(47,15)
            curve(85,51,69,13,83,33); line(74,46)
            curve(77,75,79,57,79,68)
            marks.addEllipse(in: dot(36,29,3.6))
            marks.addEllipse(in: dot(21,44,2))
            detail.move(to: point(53,24))
            detail.addCurve(to: point(45,67), control1: point(74,32), control2: point(55,54))
        case .rook, .chancellor:
            line(23,68); line(32,60); line(32,40); line(20,32)
            line(20,14); line(33,14); line(33,24); line(43,24); line(43,14)
            line(57,14); line(57,24); line(67,24); line(67,14); line(80,14)
            line(80,32); line(68,40); line(68,60); line(77,68); line(77,75)
            rule(26,33,74); rule(33,41,67); rule(33,60,67)
        case .bishop, .archbishop:
            curve(38,57,31,72,35,66)
            curve(44,20,20,45,30,32)
            curve(56,20,36,2,64,2)
            curve(62,57,70,32,80,45)
            curve(77,75,65,66,69,72)
            detail.move(to: point(61,26)); detail.addLine(to: point(48,42))
            rule(38,57,62); rule(35,64,65)
        case .king:
            line(30,61)
            curve(43,32,3,35,19,19)
            line(45,23); line(36,23); line(36,14); line(45,14)
            line(45,5); line(55,5); line(55,14); line(64,14); line(64,23)
            line(55,23); line(57,32)
            curve(70,61,81,19,97,35)
            line(77,75)
            detail.move(to: point(43,32)); detail.addLine(to: point(50,48))
            detail.addLine(to: point(57,32)); rule(30,60,70); rule(28,67,72)
        case .queen, .empress:
            line(30,60); line(12,32); line(34,46); line(28,20)
            line(44,42); line(50,13); line(56,42); line(72,20); line(66,46)
            line(88,32); line(70,60); line(77,75)
            rule(29,60,71); rule(28,67,72)
        }
        curve(100-a,84,96-a,76,100-a,79)
        line(100-a,91); p.closeSubpath()
        rule(a+8,75,92-a)
        if !pawn { rule(22,84,78) }
        if kind == .queen || kind == .empress {
            for (x,y) in [(12,30),(28,19),(50,12),(72,19),(88,30)] {
                p.addEllipse(in: dot(CGFloat(x),CGFloat(y),5))
            }
        }
        body = p
    }
}
