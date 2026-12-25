import Darwin
import Foundation

private enum TestFailure: Error { case check }
private func check(_ value: Bool) throws {
    if !value { throw TestFailure.check }
}

private func checkVectors(_ path: String) throws -> Int {
    let raw = try Data(contentsOf: URL(fileURLWithPath: path))
    guard let tests = try JSONSerialization.jsonObject(with: raw) as? [[String: Any]] else {
        throw TestFailure.check
    }
    try check(tests.count >= 9)
    for test in tests {
        guard let params = test["params"] as? [String: Any], let key = test["api_key"] as? String,
              let ts = test["ts"] as? Int, let expected = test["expected"] as? String else {
            throw TestFailure.check
        }
        var fields = [String: String]()
        for (name, value) in params {
            if let string = value as? String { fields[name] = string }
            else if let number = value as? NSNumber { fields[name] = number.stringValue }
            else if !(value is NSNull) { throw TestFailure.check }
        }
        try check(HallClient.sign(key: key, fields: fields, seconds: ts) == expected)
    }
    return tests.count
}

private actor Fixture {
    private(set) var calls = 0
    func reply(_ request: URLRequest) throws -> (Data, HTTPURLResponse) {
        calls += 1
        guard let url = request.url, let ts = request.value(forHTTPHeaderField: "ts").flatMap(Int.init),
              let signature = request.value(forHTTPHeaderField: "sign"),
              let response = HTTPURLResponse(url: url, statusCode: calls == 6 ? 302 : 200,
                                             httpVersion: nil, headerFields: nil) else {
            throw TestFailure.check
        }
        try check(request.value(forHTTPHeaderField: "x-md-global-cid") == "9007199254740993123")
        try check(request.value(forHTTPHeaderField: "api_key") == nil)
        try check(abs(TimeInterval(ts) - Date().timeIntervalSince1970) < 60)
        let read = [1, 5, 6, 7].contains(calls)
        var fields = ["slot_id": "demo +/测试&"]
        if read {
            try check(request.httpMethod == "GET" && request.httpBody == nil)
            try check(url.absoluteString == "https://openapi-sandbox.minigame.ai/openapi/v4/game/slot?slot_id=demo%20%2B%2F%E6%B5%8B%E8%AF%95%26")
        } else {
            let event = calls == 2 ? "show" : "click"
            try check(request.httpMethod == "POST")
            try check(url.absoluteString == "https://stats-sandbox.minigame.com/api/wy/report/" + event)
            fields["session_id"] = "fixture"
            fields["content_ids"] = "game_center"
            let body = try JSONDecoder().decode([String: String].self, from: request.httpBody ?? Data())
            try check(body == fields)
        }
        try check(signature == HallClient.sign(key: "fixture-only", fields: fields, seconds: ts))
        let body: String
        switch calls {
        case 1, 7: body = #"{"code":200,"data":{"hall_url":"https://example.invalid/a?via=one%2Btwo#here","request_id":"fixture","total":0,"items":[]}}"#
        case 2, 3: body = #"{"code":200,"data":{"received":1}}"#
        case 4: body = #"{"code":200,"data":{"received":0}}"#
        case 8: body = #"{"code":200,"data":{"received":2}}"#
        case 5: body = "{"
        case 6: body = #"{"code":200}"#
        default: throw TestFailure.check
        }
        return (Data(body.utf8), response)
    }
}

@main private struct NativeChecks {
    static func main() async {
        do {
            try check(CommandLine.arguments.count == 2)
            let count = try checkVectors(CommandLine.arguments[1])
            let fixture = Fixture()
            let client = try HallClient(environment: .test, clientID: "9007199254740993123",
                                        key: "fixture-only", slot: "demo +/测试&", eventsAuthorized: true,
                                        exchange: { try await fixture.reply($0) })
            let entry = try await client.load { $0.host == "example.invalid" && $0.port == nil }
            try check(entry.fresh && entry.url.absoluteString == "https://example.invalid/a?via=one%2Btwo#here")
            try await client.report(.show, entry: entry)
            try await client.report(.click, entry: entry)
            do {
                try await client.report(.click, entry: entry)
                throw TestFailure.check
            } catch HallClient.Issue.business {}
            do {
                _ = try await client.load { _ in true }
                throw TestFailure.check
            } catch HallClient.Issue.response {}
            do {
                _ = try await client.load { _ in true }
                throw TestFailure.check
            } catch HallClient.Issue.transport {}
            do {
                _ = try await client.load { _ in false }
                throw TestFailure.check
            } catch HallClient.Issue.destination {}
            do {
                try await client.report(.click, entry: entry)
                throw TestFailure.check
            } catch HallClient.Issue.business {}
            let disabled = try HallClient(environment: .test, clientID: "9007199254740993123",
                                          key: "fixture-only", slot: "demo +/测试&", eventsAuthorized: false,
                                          exchange: { try await fixture.reply($0) })
            do {
                try await disabled.report(.show, entry: entry)
                throw TestFailure.check
            } catch HallClient.Issue.disabled {}
            try check(await fixture.calls == 8)
            print("PASS Swift vectors=\(count) requests=8 injected responses only")
        } catch {
            print("FAIL Swift offline checks")
            exit(1)
        }
    }
}
