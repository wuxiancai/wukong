import Foundation
import XCTest
@testable import DaShengApp

final class LegacyASRConnectionTests: XCTestCase {
    func testSettingsCopySaysWhenToLeaveKeyBlankInBothLanguages() {
        let zh = ASRConnectionCopy(language: .simplifiedChinese)
        XCTAssertTrue(zh.keyPlaceholder.contains("地址未改"))
        XCTAssertTrue(zh.keyPlaceholder.contains("可留空"))
        XCTAssertTrue(zh.configuration.contains("已有密钥且地址不变时可留空"))
        XCTAssertTrue(zh.configuration.contains("新增连接或更换地址时，填写对应的 API Key"))
        let en = ASRConnectionCopy(language: .english)
        XCTAssertTrue(en.keyPlaceholder.contains("Leave blank"))
        XCTAssertTrue(en.keyPlaceholder.contains("same address"))
        XCTAssertTrue(en.configuration.contains("If the address has not changed, leave the API Key field blank to reuse your saved key"))
        XCTAssertTrue(en.configuration.contains("For a new connection or address, enter its API key"))
    }

    func testUsesOnlyASRCredentialsFromTheSameFile() {
        let connection = LegacyASRConnection.parse("""
            DASHENG_CLOUD_CONSENT=1
            LLM_API_KEY=a-different-synthetic-key
            export DASHENG_ASR_BASE_URL = 'https://maas.qianwenaiapi.com/compatible-mode/v1'
            DASHENG_ASR_API_KEY="synthetic-asr=key"
            """)
        XCTAssertEqual(connection?.endpoint, "https://maas.qianwenaiapi.com/compatible-mode/v1")
        XCTAssertEqual(connection?.apiKey, "synthetic-asr=key")
        XCTAssertNil(LegacyASRConnection.parse("""
            DASHENG_ASR_BASE_URL=https://maas.qianwenaiapi.com/compatible-mode/v1
            LLM_API_KEY=synthetic-llm-key
            """))
        XCTAssertNil(LegacyASRConnection.parse("""
            DASHENG_ASR_BASE_URL=https://not-qianwen.example/v1
            DASHENG_ASR_API_KEY=synthetic-asr-key
            """))
    }

    func testSavedConnectionTakesPriorityAndLegacyKeyNeverFollowsEditedAddress() {
        let qwen = "https://maas.qianwenaiapi.com/compatible-mode/v1"
        let different = "https://other.example/v1"
        let saved = ASRConnection(endpoint: qwen, apiKey: "new-key")
        let legacy = ASRConnection(endpoint: qwen, apiKey: "old-key")
        XCTAssertEqual(LegacyASRConnection.resolve(endpoint: qwen, explicitKey: "", saved: saved) {
            XCTFail("Must not look up legacy configuration when the new connection exists")
            return legacy
        }?.apiKey, "new-key")
        XCTAssertNil(LegacyASRConnection.resolve(endpoint: different, explicitKey: "", saved: nil) { legacy })
        XCTAssertEqual(LegacyASRConnection.resolve(endpoint: different, explicitKey: "manual-key", saved: saved) { legacy }?.apiKey,
                       "manual-key")
    }

    func testIsolatedRuntimeDoesNotReadSharedOrProjectConfigurationUnlessExplicitlyPointedAtIt() {
        let home = URL(fileURLWithPath: "/fixtures/home")
        let project = URL(fileURLWithPath: "/fixtures/project")
        let environment = ["DASHENG_DATA_ROOT": "/fixtures/test-data", "DASHENG_PROJECT_ROOT": project.path]
        XCTAssertEqual(LegacyASRConnection.envFile(environment: environment, home: home,
                                                   project: project, packaged: true)?.path,
                       "/fixtures/test-data/.env")
        XCTAssertEqual(LegacyASRConnection.envFile(environment: environment.merging(
            ["DASHENG_ASR_LEGACY_ENV_PATH": "/fixtures/old/.env"], uniquingKeysWith: { _, new in new }),
            home: home, project: project, packaged: true)?.path, "/fixtures/old/.env")
        XCTAssertEqual(LegacyASRConnection.envFile(environment: [:], home: home,
                                                   project: project, packaged: true)?.path,
                       "/fixtures/home/Library/Application Support/DaSheng/.env")
    }
}
