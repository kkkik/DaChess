import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
#if canImport(UIKit)
import Security

enum CoachKey {
    static var query: [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: "app.dachess.coach",
         kSecAttrAccount as String: "groq"]
    }

    static func read() -> String? {
        var q = query
        q[kSecReturnData as String] = true
        var result: CFTypeRef?
        guard SecItemCopyMatching(q as CFDictionary, &result) == errSecSuccess,
              let bytes = result as? Data else { return nil }
        return String(data: bytes, encoding: .utf8)
    }

    static func store(_ key: String) -> Bool {
        if key.isEmpty {
            let status = SecItemDelete(query as CFDictionary)
            return status == errSecSuccess || status == errSecItemNotFound
        }
        let value: [String: Any] = [kSecValueData as String: Data(key.utf8),
            kSecAttrAccessible as String: kSecAttrAccessibleWhenUnlockedThisDeviceOnly]
        let status = SecItemUpdate(query as CFDictionary, value as CFDictionary)
        if status == errSecItemNotFound {
            return SecItemAdd(query.merging(value) { _, next in next } as CFDictionary, nil) == errSecSuccess
        }
        return status == errSecSuccess
    }
}
#endif

struct Coaching: Decodable {
    struct Note: Decodable {
        let ply: Int
        var grade: Grade
        let explanation: String
    }
    let summary: String
    var notes: [Note]
}

enum Groq {
    enum Failure: Error { case credentials, limit, invalid, unavailable }

    private struct Envelope: Decodable {
        struct Choice: Decodable {
            struct Message: Decodable { let content: String }
            let message: Message
        }
        let choices: [Choice]
    }

    static func payload(_ rows: [TurnReview], range: Range<Int>, result: ResultState, l: Language) throws -> Data {
        let first = rows[0].before
        let full = rows.map { "\($0.id + 1) \($0.notation)" }.joined(separator: " ")
        let transcript = full.count <= 16000 ? full : rows[max(0,range.lowerBound-40)..<min(rows.count,range.upperBound+40)]
            .map { "\($0.id + 1) \($0.notation)" }.joined(separator: " ")
        let prompt = """
        You are a chess coach. Write exclusively in \(l.ar ? "Arabic" : "English"). Return one JSON object with
        summary (a concise whole-game lesson based on the supplied transcript) and notes (an array with one
        object for each requested ply, each containing integer ply, grade in English and explanation).
        For every ply choose exactly one lowercase grade from its allowed list. Use the actual follow-up
        and positional context for close calls. Loss is in centipawns. Prefer bad for substantial errors
        and brilliant only for a challenging sound sacrifice. Do not penalize a good move for a later error.
        Use the current board, earlier moves, actual replies and later consequences. For each explanation write
        at most two specific sentences about the move and the verified alternative. Do not invent variations.
        Local evaluations are from the mover's perspective; +/-500000 or beyond means forced mate.
        Board rows go rank 8 to rank 1. Uppercase white, lowercase black. X is an impassable square.
        C = rook+knight, A = bishop+knight, V = pawn+knight, E = queen with a rechargeable knight leap.
        A plus between squares means fusion. Ghosts cannot attack. Analyze with full information.
        """
        let facts = rows[range].map { item -> String in
            let p = item.before
            let board = (0..<8).reversed().map { rank in
                (0..<8).map { file -> String in
                    let s = rank * 8 + file
                    guard let piece = p.board[s] else { return p.open(s) ? "." : "X" }
                    return piece.side == .white ? piece.kind.rawValue : piece.kind.rawValue.lowercased()
                }.joined()
            }.joined(separator: "/")
            let limited = p.board.indices.compactMap { s -> String? in
                var flags = ""
                if p.board[s]?.tired == true { flags += " tired" }
                if p.board[s]?.refusing == true { flags += " refusing" }
                if p.visits[s] == 2 { flags += " collapsing" }
                return flags.isEmpty ? nil : coordinate(s) + flags
            }.joined(separator: ",")
            let c = item.comparison
            return "ply \(item.id+1) \(p.turn) before \(board) \(limited) played \(item.notation) score \(c.playedScore) best \(item.suggestion) score \(c.score) loss \(c.loss) allowed \(item.allowed.map(\.rawValue).joined(separator: ",")) depth \(c.depth)"
        }.joined(separator: "\n")
        let user = """
        \(first.kind.rawValue) opening \(first.id) \(first.rules). Result \(l.result(result)).
        Transcript \(transcript)
        Requested plies
        \(facts)
        """
        let body: [String: Any] = ["model": "llama-3.3-70b-versatile", "temperature": 0.15,
            "response_format": ["type":"json_object"], "max_completion_tokens": 3000,
            "messages": [["role":"system", "content":prompt],["role":"user", "content":user]]]
        return try JSONSerialization.data(withJSONObject: body)
    }

    static func decode(_ data: Data, rows: [TurnReview], range: Range<Int>) throws -> Coaching {
        guard data.count < 200_000,
              let text = try? JSONDecoder().decode(Envelope.self, from: data).choices.first?.message.content,
              var result = try? JSONDecoder().decode(Coaching.self, from: Data(text.utf8)),
              !result.summary.isEmpty, result.summary.count <= 2000,
              result.notes.count == range.count else { throw Failure.invalid }
        result.notes.sort { $0.ply < $1.ply }
        for (i, index) in range.enumerated() {
            let note = result.notes[i]
            guard note.ply == index + 1, !note.explanation.isEmpty, note.explanation.count <= 1400,
                  rows[index].allowed.contains(note.grade) else { throw Failure.invalid }
        }
        return result
    }

    static func analyze(_ rows: [TurnReview], result: ResultState, l: Language,
                        key: String, progress: @Sendable (Int) async -> Void) async throws -> Coaching {
        guard !rows.isEmpty, !key.isEmpty else { throw Failure.credentials }
        let config = URLSessionConfiguration.ephemeral
        config.urlCache = nil
        let session = URLSession(configuration: config)
        defer { session.invalidateAndCancel() }
        var notes: [Coaching.Note] = []
        var summary = ""
        for offset in stride(from: 0, to: rows.count, by: 10) {
            try Task.checkCancellation()
            let range = offset..<min(offset + 10, rows.count)
            var request = URLRequest(url: URL(string: "https://api.groq.com/openai/v1/chat/completions")!,
                                     timeoutInterval: 55)
            request.httpMethod = "POST"
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.setValue("Bearer " + key, forHTTPHeaderField: "Authorization")
            request.httpBody = try payload(rows, range: range, result: result, l: l)
            let (data, response) = try await session.data(for: request)
            switch (response as? HTTPURLResponse)?.statusCode {
            case 401, 403: throw Failure.credentials
            case 429: throw Failure.limit
            case 200: break
            default: throw Failure.unavailable
            }
            let batch = try decode(data, rows: rows, range: range)
            summary = batch.summary
            notes += batch.notes
            await progress(notes.count)
        }
        return Coaching(summary: summary, notes: notes)
    }
}
