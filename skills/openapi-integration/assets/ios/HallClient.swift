import CryptoKit
import Foundation

private final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

// One client per placement. Keep the client and its entries together across view updates.
struct HallClient {
    enum Environment {
        case test, prod

        var slotHost: String {
            self == .test ? "openapi-sandbox.minigame.ai" : "openapi.minigame.ai"
        }

        var eventHost: String {
            self == .test ? "stats-sandbox.minigame.com" : "stats.minigame.com"
        }
    }

    enum Event: String { case show, click }
    enum Issue: Error { case configuration, disabled, scope, transport, response, business, destination }
    typealias Exchange = (URLRequest) async throws -> (Data, HTTPURLResponse)

    struct Entry {
        let url: URL
        let requestID: String?
        fileprivate let owner: UUID
        fileprivate let fetched: Date
        var fresh: Bool { (0.0..<86400.0).contains(Date().timeIntervalSince(fetched)) }
    }

    private struct Envelope<Payload: Decodable>: Decodable {
        let code: Int
        let data: Payload?
    }

    private struct Slot: Decodable {
        struct Item: Decodable {}
        let total: Int
        let items: [Item]
        let hall_url: String
        let request_id: String?
    }

    private struct Receipt: Decodable { let received: Int }

    private let owner = UUID()
    private let environment: Environment
    private let clientID, key, slot: String
    private let exchange: Exchange
    let eventsAuthorized: Bool

    // An injected exchange lets tests examine requests without opening a socket.
    init(environment: Environment, clientID: String, key: String, slot: String,
         eventsAuthorized: Bool, exchange: @escaping Exchange) throws {
        guard !clientID.isEmpty, clientID.utf8.allSatisfy({ (48...57).contains($0) }),
              !key.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !slot.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
            throw Issue.configuration
        }
        self.environment = environment
        self.clientID = clientID
        self.key = key
        self.slot = slot
        self.eventsAuthorized = eventsAuthorized
        self.exchange = exchange
    }

    // Supply this function as the exchange only after authorizing live reads.
    static func authorizedNetwork(_ request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 5
        config.timeoutIntervalForResource = 10
        config.httpCookieStorage = nil
        config.httpShouldSetCookies = false
        config.urlCredentialStorage = nil
        config.urlCache = nil
        let session = URLSession(configuration: config, delegate: NoRedirect(), delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        let (data, response) = try await session.data(for: request)
        guard let http = response as? HTTPURLResponse else { throw Issue.transport }
        return (data, http)
    }

    static func sign(key: String, fields: [String: String], seconds: Int) -> String {
        let excluded = ["request_id", "event_id", "sign", "x-user-ip", "x-md-global-cid"]
        var values = fields.filter { !excluded.contains($0.key) && !$0.value.isEmpty }
        values["ts"] = String(seconds)
        let canonical = values.keys.sorted().map { $0 + "=" + values[$0]! }.joined(separator: "&")
        return SHA256.hash(data: Data((key + canonical).utf8))
            .map { String(format: "%02x", $0) }.joined()
    }

    private func send<Payload: Decodable>(_ event: Event?, fields: [String: String]) async throws -> Payload {
        try Task.checkCancellation()
        var target = URLComponents()
        target.scheme = "https"
        if let event = event {
            target.host = environment.eventHost
            target.path = "/api/wy/report/" + event.rawValue
        } else {
            target.host = environment.slotHost
            target.path = "/openapi/v4/game/slot"
            let safe = CharacterSet(charactersIn: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-._~")
            guard let encoded = slot.addingPercentEncoding(withAllowedCharacters: safe) else {
                throw Issue.configuration
            }
            target.percentEncodedQuery = "slot_id=" + encoded
        }
        guard let url = target.url else { throw Issue.configuration }
        var request = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 5)
        let ts = Int(Date().timeIntervalSince1970)
        request.setValue(clientID, forHTTPHeaderField: "x-md-global-cid")
        request.setValue(String(ts), forHTTPHeaderField: "ts")
        request.setValue(Self.sign(key: key, fields: fields, seconds: ts), forHTTPHeaderField: "sign")
        request.httpMethod = event == nil ? "GET" : "POST"
        if event != nil {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
            request.httpBody = try JSONEncoder().encode(fields)
        }
        let result: (Data, HTTPURLResponse)
        do { result = try await exchange(request) }
        catch {
            try Task.checkCancellation()
            throw Issue.transport
        }
        try Task.checkCancellation()
        guard (200..<300).contains(result.1.statusCode) else { throw Issue.transport }
        guard let envelope = try? JSONDecoder().decode(Envelope<Payload>.self, from: result.0) else {
            throw Issue.response
        }
        guard envelope.code == 200 else { throw Issue.business }
        guard let payload = envelope.data else { throw Issue.response }
        return payload
    }

    func load(allows: (URL) -> Bool) async throws -> Entry {
        let data: Slot = try await send(nil, fields: ["slot_id": slot])
        guard data.items.isEmpty, data.total == 0 else { throw Issue.response }
        guard let url = URL(string: data.hall_url), url.absoluteString == data.hall_url,
              url.scheme?.lowercased() == "https", url.host?.isEmpty == false,
              url.user == nil, url.password == nil, allows(url) else { throw Issue.destination }
        return Entry(url: url, requestID: data.request_id, owner: owner, fetched: Date())
    }

    func report(_ event: Event, entry: Entry) async throws {
        guard eventsAuthorized else { throw Issue.disabled }
        guard entry.owner == owner else { throw Issue.scope }
        var body = ["slot_id": slot, "content_ids": "game_center"]
        if let id = entry.requestID, !id.isEmpty { body["session_id"] = id }
        let receipt: Receipt = try await send(event, fields: body)
        guard receipt.received == 1 else { throw Issue.business }
    }
}
