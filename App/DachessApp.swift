import SwiftUI

@main
@MainActor
struct DachessApp: App {
    @State private var game = GameModel()

    var body: some Scene {
        WindowGroup {
            RootView(game: game)
                .environment(\.layoutDirection, game.arabic ? .rightToLeft : .leftToRight)
                .environment(\.locale, Locale(identifier: game.arabic ? "ar" : "en"))
                .preferredColorScheme(.dark)
                .tint(Color(hex: game.theme.accent))
        }
    }
}
