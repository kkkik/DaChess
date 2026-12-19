// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Chess1048",
    platforms: [.iOS(.v17), .macOS(.v14)],
    targets: [
        .target(name: "ChessCore", path: ".", exclude: [
            "App/DachessApp.swift", "Server", "Views", "Resources", "Tests", "README.md", "project.yml"
        ], sources: ["Models", "Engine", "AI", "App/GameModel.swift"]),
        .testTarget(name: "ChessCoreTests", dependencies: ["ChessCore"], path: "Tests")
    ]
)
