import XCTest
@testable import DaShengApp

final class HistoryCopyFeedbackTests: XCTestCase {
    func testHistoryCopiesOnlyItsOwnTextAndReportsTheActualWriteResult() {
        for succeeds in [false, true] {
            var calls: [String] = []
            let result = writeHistoryCopy("synthetic text", clear: {
                calls.append("clear")
            }, write: {
                calls.append($0)
                return succeeds
            })
            XCTAssertEqual(calls, ["clear", "synthetic text"])
            XCTAssertEqual(result, succeeds)
        }
    }
}
