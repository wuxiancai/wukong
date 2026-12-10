import XCTest
@testable import DaShengApp

final class PrivacyUsageStatsTests: XCTestCase {
    func testLocalPrivacyClearCopyNamesDeletedAndRetainedDataInBothLanguages() {
        let chinese = LocalPrivacyClearCopy(language: .simplifiedChinese)
        XCTAssertEqual(chinese.action, "清空本机历史和上云统计")
        XCTAssertTrue(chinese.question.contains("转写和回复"))
        XCTAssertTrue(chinese.question.contains("本地上云统计"))
        XCTAssertTrue(chinese.retained.contains("保留普通动作审计和风险审计"))
        XCTAssertTrue(chinese.retained.contains("不删除云端服务商的记录"))
        XCTAssertTrue(chinese.retained.contains("不改动上云授权"))

        let english = LocalPrivacyClearCopy(language: .english)
        XCTAssertEqual(english.action, "Clear local history and cloud usage stats")
        XCTAssertTrue(english.question.contains("transcripts and replies"))
        XCTAssertTrue(english.question.contains("locally stored cloud usage stats"))
        XCTAssertTrue(english.retained.contains("Action and risk audit records are kept"))
        XCTAssertTrue(english.retained.contains("Records at cloud providers are not deleted"))
        XCTAssertTrue(english.retained.contains("Cloud consent, permissions, and voice aliases are unchanged"))
    }

    func testAudioAttemptsAreDisplayedSeparatelyInBothLanguages() {
        let stats = PrivacyUsageStats(categories: [
            "asr_audio": 2,
            "asr_synthetic_sample": 1,
        ])
        XCTAssertEqual(
            stats.categorySummary(language: .english),
            "Voice recordings 2 · Synthetic test clips 1"
        )
        XCTAssertEqual(
            stats.categorySummary(language: .simplifiedChinese),
            "主动录音 2 · 合成测试样句 1"
        )
    }
}
