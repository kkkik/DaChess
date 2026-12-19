import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

struct WireRequest: Codable {
    var name: String?
    var token: String?
    var ply: Int = 0
    var move: Move?
    var leave: Bool?
    var tempo: Tempo?
    var variant: GameKind?
    var resign: Bool?
}

struct WireReply: Codable {
    var token: String?
    var opponent: String?
    var side: Side?
    var start: Int?
    var moves: [Move] = []
    var ended = false
    var error: String?
    var clock: DuelClock?
    var variant: GameKind?
    var resigned: Side?
}

struct OnlineClient {
    let url: URL

    static func endpoint(_ raw: String) -> URL? {
        guard let url = URL(string: raw), url.scheme == "https", url.host != nil,
              url.user == nil, url.password == nil, url.query == nil, url.fragment == nil else { return nil }
        return url
    }

    func send(_ body: WireRequest) async throws -> WireReply {
        var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 8)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(body)
        let (data, response) = try await URLSession.ephemeralDachess.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200,
              data.count <= 262144 else { throw URLError(.badServerResponse) }
        let reply = try JSONDecoder().decode(WireReply.self, from: data)
        guard reply.error == nil, reply.opponent.map(Alias.valid) ?? true else {
            throw URLError(.badServerResponse)
        }
        return reply
    }
}

private extension URLSession {
    static let ephemeralDachess = URLSession(configuration: .ephemeral)
}
