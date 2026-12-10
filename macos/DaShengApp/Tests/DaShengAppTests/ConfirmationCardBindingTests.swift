import Foundation
import XCTest
@testable import DaShengApp

final class ConfirmationCardBindingTests: XCTestCase {
    private func card(token: String = "fixture-card", index: Int = 1, expired: Bool = false) -> ConfirmationState {
        ConfirmationState(index: index, message: "测试卡", risk: "R3", token: token,
                          expiresAt: Date().addingTimeInterval(expired ? -1 : 60))
    }

    @MainActor
    func testRetainedConfirmationAndCancelCallbacksMustNotDismissNewCard() {
        for shouldConfirm in [true, false] {
            let client = EngineClient()
            let old = card(token: "fixture-old")
            let next = card(token: "fixture-next")
            var commands: [EngineCommand] = []
            client.confirmation = old
            let fromOldRender = {
                client.answerConfirmation(
                    index: old.index, token: old.token, confirmed: shouldConfirm
                ) { commands.append($0) }
            }
            client.confirmation = next
            fromOldRender()

            XCTAssertTrue(commands.isEmpty)
            XCTAssertEqual(client.confirmation, next)
        }
    }

    @MainActor
    func testMissingInvalidOrExpiredIdentityDoesNotSendOrDismissCard() {
        for shouldConfirm in [true, false] {
            for (active, index, token) in [
                (nil, 1, "fixture-card"),
                (card(token: ""), 1, ""),
                (card(), 2, "fixture-card"),
                (card(expired: true), 1, "fixture-card")
            ] {
                let client = EngineClient()
                var commands: [EngineCommand] = []
                client.confirmation = active
                client.answerConfirmation(index: index, token: token, confirmed: shouldConfirm) {
                    commands.append($0)
                }
                XCTAssertTrue(commands.isEmpty)
                XCTAssertEqual(client.confirmation, active)
            }
        }
    }

    @MainActor
    func testCurrentConfirmationAndCancelSendOnlyTheRenderedProofOnce() {
        for shouldConfirm in [true, false] {
            let client = EngineClient()
            let current = card(index: 2)
            var commands: [EngineCommand] = []
            client.confirmation = current
            for _ in 0..<2 {
                client.answerConfirmation(index: current.index, token: current.token, confirmed: shouldConfirm) {
                    commands.append($0)
                }
            }
            XCTAssertNil(client.confirmation)
            XCTAssertEqual(commands.count, 1)
            XCTAssertEqual(commands.first?.type, shouldConfirm ? "confirm_execution" : "cancel_confirmation")
            XCTAssertEqual(commands.first?.index, current.index)
            XCTAssertEqual(commands.first?.token, current.token)
        }
    }
}
