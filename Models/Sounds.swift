import Foundation
#if canImport(UIKit)
import AVFoundation
#endif

enum Cue: String, CaseIterable {
    case move, capture, castle, check, mate

    static func forMove(_ move: Move, capture: Bool, check: Bool, result: ResultState) -> Cue {
        if case .mate = result { return .mate }
        if check { return .check }
        if move.castleRook != nil { return .castle }
        return capture ? .capture : .move
    }
}

#if canImport(UIKit)
@MainActor
final class Sounds {
    static let shared = Sounds()
    private var bank: [Cue: AVAudioPlayer] = [:]
    private init() {
        try? AVAudioSession.sharedInstance().setCategory(.ambient, mode: .default)
        for cue in Cue.allCases {
            guard let url = Bundle.main.url(forResource: cue.rawValue, withExtension: "wav"),
                  let clip = try? AVAudioPlayer(contentsOf: url) else { continue }
            clip.prepareToPlay()
            bank[cue] = clip
        }
    }

    func play(_ cue: Cue) {
        guard let clip = bank[cue] else { return }
        clip.currentTime = 0
        clip.play()
    }
}
#endif
