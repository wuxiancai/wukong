import XCTest
@testable import DaShengApp

final class PrivacyUsageStatsTests: XCTestCase {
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
