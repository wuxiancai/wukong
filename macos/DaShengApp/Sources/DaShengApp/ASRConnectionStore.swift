import Foundation
import Security

struct ASRConnection: Codable {
    let endpoint: String
    let apiKey: String
}

enum ASRConnectionStore {
    private static func query(_ profile: String) -> [String: Any] {
        [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: (Bundle.main.bundleIdentifier ?? "com.dasheng.voice-agent") + ".asr",
            kSecAttrAccount as String: profile
        ]
    }

    static func save(_ connection: ASRConnection, profile: String) -> Bool {
        guard let data = try? JSONEncoder().encode(connection) else { return false }
        var item = query(profile)
        item[kSecValueData as String] = data
        return SecItemAdd(item as CFDictionary, nil) == errSecSuccess
    }

    static func read(_ profile: String) -> ASRConnection? {
        var item = query(profile)
        item[kSecReturnData as String] = true
        item[kSecMatchLimit as String] = kSecMatchLimitOne
        var result: CFTypeRef?
        guard SecItemCopyMatching(item as CFDictionary, &result) == errSecSuccess,
              let data = result as? Data else { return nil }
        return try? JSONDecoder().decode(ASRConnection.self, from: data)
    }

    static func remove(_ profile: String) {
        SecItemDelete(query(profile) as CFDictionary)
    }
}
