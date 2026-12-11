import Foundation
import Security

struct ASRConnection: Codable {
    let endpoint: String
    let apiKey: String
}

enum CloudConnectionPurpose: String {
    case speechRecognition = "asr"
    case semanticInterpretation = "semantic"

    func service(bundleIdentifier: String) -> String { bundleIdentifier + "." + rawValue }
}

enum ASRConnectionStore {
    private static func query(_ profile: String, purpose: CloudConnectionPurpose) -> [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: purpose.service(bundleIdentifier: Bundle.main.bundleIdentifier ?? "com.dasheng.voice-agent"),
            kSecAttrAccount as String: profile
        ]
    }

    static func save(_ connection: ASRConnection, profile: String,
                     purpose: CloudConnectionPurpose = .speechRecognition) -> Bool {
        guard let data = try? JSONEncoder().encode(connection) else { return false }
        var item = query(profile, purpose: purpose)
        item[kSecValueData as String] = data
        return SecItemAdd(item as CFDictionary, nil) == errSecSuccess
    }

    static func read(_ profile: String, purpose: CloudConnectionPurpose = .speechRecognition) -> ASRConnection? {
        var item = query(profile, purpose: purpose)
        item[kSecReturnData as String] = true
        item[kSecMatchLimit as String] = kSecMatchLimitOne
        var result: CFTypeRef?
        guard SecItemCopyMatching(item as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data else { return nil }
        return try? JSONDecoder().decode(ASRConnection.self, from: data)
    }

    static func remove(_ profile: String, purpose: CloudConnectionPurpose = .speechRecognition) {
        SecItemDelete(query(profile, purpose: purpose) as CFDictionary)
    }
}

// Legacy configuration supplies a connection draft only, never a model or consent.
enum LegacyASRConnection {
    static func resolve(endpoint: String, explicitKey: String, saved: ASRConnection?,
                        legacy: () -> ASRConnection?) -> ASRConnection? {
        guard !endpoint.isEmpty else { return nil }
        if !explicitKey.isEmpty { return ASRConnection(endpoint: endpoint, apiKey: explicitKey) }
        if let saved { return saved.endpoint == endpoint ? saved : nil }
        guard let candidate = legacy(), candidate.endpoint == endpoint else { return nil }
        return candidate
    }

    static func envFile(environment: [String: String], home: URL,
                        project: URL?, packaged: Bool) -> URL? {
        func absoluteURL(_ key: String) -> URL? {
            guard let path = environment[key], path.hasPrefix("/") else { return nil }
            return URL(fileURLWithPath: path)
        }
        if let source = absoluteURL("DASHENG_ASR_LEGACY_ENV_PATH") { return source }
        if let data = absoluteURL("DASHENG_DATA_ROOT") { return data.appendingPathComponent(".env") }
        if let source = absoluteURL("DASHENG_PROJECT_ROOT") { return source.appendingPathComponent(".env") }
        if packaged {
            return home.appendingPathComponent("Library/Application Support/DaSheng/.env")
        }
        return project?.appendingPathComponent(".env")
    }

    static func read(_ file: URL) -> ASRConnection? {
        guard let contents = try? String(contentsOf: file, encoding: .utf8) else { return nil }
        return parse(contents)
    }

    static func parse(_ contents: String) -> ASRConnection? {
        let whitespace = CharacterSet.whitespacesAndNewlines
        var values: [String: String] = [:]
        for raw in contents.split(whereSeparator: \.isNewline) {
            var line = raw.trimmingCharacters(in: whitespace)
            if line.hasPrefix("export ") { line.removeFirst("export ".count) }
            guard let equals = line.firstIndex(of: "=") else { continue }
            let name = line[..<equals].trimmingCharacters(in: whitespace)
            guard name == "DASHENG_ASR_BASE_URL" || name == "DASHENG_ASR_API_KEY" else { continue }
            var value = line[line.index(after: equals)...].trimmingCharacters(in: whitespace)
            if value.count >= 2, let quote = value.first, quote == "\"" || quote == "'", value.last == quote {
                value = String(value.dropFirst().dropLast()).trimmingCharacters(in: whitespace)
            }
            values[name] = value
        }
        guard let endpoint = values["DASHENG_ASR_BASE_URL"],
              let key = values["DASHENG_ASR_API_KEY"], !key.isEmpty, key != "YOUR_ASR_API_KEY" else { return nil }
        // Do not load legacy keys for arbitrary destinations. The settings UI still
        // supports explicit credentials for other providers.
        let qwen = #"^https://(?:maas\.qianwenaiapi\.com/(?:api|compatible-mode)/v1|[a-z0-9-]+\.(?:cn-beijing|ap-southeast-1)\.maas\.aliyuncs\.com/api/v1)/?$"#
        guard endpoint.range(of: qwen, options: .regularExpression) != nil,
              endpoint.range(of: "YOUR_WORKSPACE_ID", options: .caseInsensitive) == nil else { return nil }
        return ASRConnection(endpoint: endpoint, apiKey: key)
    }
}

enum SemanticConnectionDraft {
    static func resolve(endpoint: String, explicitKey: String, saved: ASRConnection?) -> ASRConnection? {
        let address = endpoint.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: #"/+$"#, with: "", options: .regularExpression)
        guard !address.isEmpty else { return nil }
        let key = explicitKey.trimmingCharacters(in: .whitespacesAndNewlines)
        if !key.isEmpty { return ASRConnection(endpoint: address, apiKey: key) }
        return saved?.endpoint == address ? saved : nil
    }
}

struct SemanticCredentialStore {
    let save: (ASRConnection, String) -> Bool
    let read: (String) -> ASRConnection?
    let remove: (String) -> Void

    static let keychain = Self(
        save: { ASRConnectionStore.save($0, profile: $1, purpose: .semanticInterpretation) },
        read: { ASRConnectionStore.read($0, purpose: .semanticInterpretation) },
        remove: { ASRConnectionStore.remove($0, purpose: .semanticInterpretation) }
    )
}
