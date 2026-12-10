import Foundation
import XCTest
@testable import DaShengApp

final class EngineSafetyNoticeTests: XCTestCase {
    private func event(_ data: String) throws -> EngineEvent {
        try JSONDecoder().decode(EngineEvent.self, from: Data(data.utf8))
    }

    @MainActor
    func testActiveNoticeUsesSelectedLanguageAndDistinguishesUnknownFromLocked() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"safety_blocked","reason":"screen_lock_unknown","message":"安全状态未知"}"#))
        XCTAssertEqual(client.visibleErrorMessage(language: .simplifiedChinese), "安全状态未知")
        XCTAssertEqual(
            client.visibleErrorMessage(language: .english),
            "Cannot verify screen lock. Voice input is paused."
        )
        client.handle(try event(#"{"type":"safety_blocked","reason":"screen_locked"}"#))
        XCTAssertEqual(client.visibleErrorMessage(language: .english), "Screen locked. New voice commands are blocked.")
        XCTAssertEqual(client.status, .paused)
    }

    @MainActor
    func testKnownPauseReasonsAndOwnLockHaveEnglishCopy() throws {
        let client = EngineClient()
        for (reason, expected) in [
            ("secure_input", "Secure input detected. Microphone and dictation paused."),
            ("state_check_failed", "Safety check failed. Voice input is paused."),
            ("system_session_suspended", "Voice input paused while the Mac was asleep or switched sessions. Back at your desktop, press Option + Space."),
        ] {
            client.handle(try event("{\"type\":\"safety_paused\",\"reason\":\"\(reason)\"}"))
            XCTAssertEqual(client.visibleErrorMessage(language: .english), expected)
        }
        client.handle(try event(#"{"type":"engine_stopped","reason":"lock_requested"}"#))
        XCTAssertEqual(client.visibleErrorMessage(language: .english), "Unlock your Mac, then restart the voice engine from the DaSheng menu.")
    }

    @MainActor
    func testUnknownErrorsAndResumeNeverKeepStaleTranslation() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"microphone_busy","message":"麦克风正在被其他 App 使用，请稍后重试"}"#))
        XCTAssertEqual(client.visibleErrorMessage(language: .english), "Another app is using the microphone. Try again.")
        client.handle(try event(#"{"type":"error","message":"Future engine detail"}"#))
        XCTAssertEqual(client.visibleErrorMessage(language: .english), "Future engine detail")
        client.handle(try event(#"{"type":"safety_resumed"}"#))
        XCTAssertNil(client.visibleErrorMessage(language: .english))
    }
    @MainActor
    func testOldConfirmationResultsDoNotAlterNewConfirmation() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"plan","steps":[{"index":1,"description":"新步骤","risk":"R3"}]}"#))
        client.handle(try event(#"{"type":"confirmation_required","index":1,"risk":"R3","token":"new"}"#))
        for type in ["confirmation_expired", "confirmation_cancelled", "action_finished", "plan_stopped"] {
            client.handle(try event("{\"type\":\"\(type)\",\"token\":\"old\",\"index\":1,\"status\":\"cancelled\"}"))
            XCTAssertEqual(client.confirmation?.token, "new")
            XCTAssertEqual(client.actions.first?.status, "waiting_confirmation")
            XCTAssertNil(client.errorMessage)
        }
        client.handle(try event(#"{"type":"confirmation_cancelled","token":"new","index":1,"message":"已取消"}"#))
        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.actions.first?.status, "cancelled")
        XCTAssertEqual(client.errorMessage, "已取消")
    }

    @MainActor
    func testSystemPauseMarksOnlyUnstartedStepsCancelled() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"plan","steps":[{"index":1,"description":"已完成","risk":"R1"},{"index":2,"description":"已派发","risk":"R1"},{"index":3,"description":"等待确认","risk":"R3"},{"index":4,"description":"待开始","risk":"R1"}]}"#))
        client.handle(try event(#"{"type":"action_finished","index":1,"status":"success","message":"已验证"}"#))
        client.handle(try event(#"{"type":"action_started","index":2}"#))
        client.handle(try event(#"{"type":"confirmation_required","index":3,"risk":"R3","token":"cleared"}"#))
        client.handle(try event(#"{"type":"safety_blocked","reason":"system_session_suspended"}"#))

        XCTAssertNil(client.confirmation)
        XCTAssertEqual(client.actions.map(\.status), ["success", "running", "cancelled", "cancelled"])
        XCTAssertEqual(client.actions.first?.message, "已验证")
        XCTAssertEqual(client.actions.last?.message, "已取消，未执行")
        XCTAssertEqual(client.actions.map { $0.statusTitle(language: .simplifiedChinese) },
                       ["成功", "进行中", "已取消", "已取消"])
        XCTAssertEqual(client.actions.last?.statusTitle(language: .english), "Cancelled")
        XCTAssertEqual(client.actions.last?.accessibilitySummary(language: .simplifiedChinese),
                       "待开始，已取消，未执行")
    }

    func testHUDActionAccessibilityIncludesDetailAndDoesNotRepeatStatus() {
        let failed = HUDAction(id: 1, description: "Open App", risk: "R1", status: "failure",
                               message: "Target is not installed")
        XCTAssertEqual(failed.accessibilitySummary(language: .english),
                       "Open App, Failed, Target is not installed")
        let waiting = HUDAction(id: 2, description: "Lock screen", risk: "R3",
                                status: "waiting_confirmation", message: "Needs confirmation")
        XCTAssertEqual(waiting.accessibilitySummary(language: .english),
                       "Lock screen, Needs confirmation")
        let pending = HUDAction(id: 3, description: "报时", risk: "R0", status: "pending", message: nil)
        XCTAssertEqual(pending.accessibilitySummary(language: .simplifiedChinese), "报时，待执行")
    }

    @MainActor
    func testRepeatedFinalTranscriptStartsNewHUDPlan() throws {
        let client = EngineClient()
        let transcript = try event(#"{"type":"transcript","text":"静音，取消静音","final":true}"#)
        let plan = try event(#"{"type":"plan","steps":[{"index":1,"description":"静音","risk":"R1"}]}"#)
        client.handle(transcript)
        client.handle(plan)
        client.handle(try event(#"{"type":"action_finished","index":1,"status":"success","message":"第一轮完成"}"#))

        client.handle(transcript)
        client.handle(plan)
        XCTAssertEqual(client.actions.first?.status, "pending")
        XCTAssertNil(client.actions.first?.message)
    }

    @MainActor
    func testPartialOrConfirmationTranscriptPreservesCurrentPlan() throws {
        let client = EngineClient()
        let plan = try event(#"{"type":"plan","steps":[{"index":1,"description":"旧步骤","risk":"R1"}]}"#)
        client.handle(try event(#"{"type":"transcript","text":"完整命令","final":true}"#))
        client.handle(plan)
        client.handle(try event(#"{"type":"action_finished","index":1,"status":"success"}"#))
        client.handle(try event(#"{"type":"transcript","text":"确","final":false}"#))
        XCTAssertEqual(client.actions.first?.status, "success")
        client.handle(try event(#"{"type":"transcript","text":"确认执行","final":true}"#))
        client.handle(plan)
        XCTAssertEqual(client.actions.first?.status, "success")
    }

    @MainActor
    func testEngineContinuationPreservesCompletedStepsForNamedOption() throws {
        let client = EngineClient()
        let plan = try event(#"{"type":"plan","steps":[{"index":1,"description":"先完成","risk":"R1"}]}"#)
        client.handle(plan)
        client.handle(try event(#"{"type":"action_finished","index":1,"status":"success"}"#))
        client.handle(try event(#"{"type":"recording","active":true,"continues_plan":true}"#))
        XCTAssertEqual(client.actions.first?.status, "success")
        client.handle(try event(#"{"type":"transcript","text":"TextEdit","final":true,"continues_plan":true}"#))
        client.handle(plan)
        XCTAssertEqual(client.actions.first?.status, "success")

        client.handle(try event(#"{"type":"transcript","text":"2","final":true,"continues_plan":false}"#))
        XCTAssertTrue(client.actions.isEmpty)
    }

    @MainActor
    func testStoppedPlanClearsRemainingStepsButKeepsCompletedStepsUndo() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"plan","steps":[{"index":1,"description":"成功","risk":"R1"},{"index":2,"description":"失败","risk":"R1"},{"index":3,"description":"未开始","risk":"R2"}]}"#))
        client.handle(try event(#"{"type":"action_finished","index":1,"status":"success"}"#))
        client.handle(try event(#"{"type":"action_finished","index":2,"status":"failure"}"#))
        client.handle(try event(#"{"type":"confirmation_required","index":3,"risk":"R2","token":"expired"}"#))
        client.handle(try event(#"{"type":"undo_available","token":"fixture"}"#))
        client.handle(try event(#"{"type":"plan_stopped"}"#))

        XCTAssertNil(client.confirmation)
        XCTAssertTrue(client.undoAvailable)
        XCTAssertEqual(client.actions.map(\.status), ["success", "failure", "cancelled"])
    }

    @MainActor
    func testHUDUndoRequiresCurrentTokenAndIgnoresMissingToken() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"undo_available"}"#))
        XCTAssertFalse(client.undoAvailable)
        client.handle(try event(#"{"type":"undo_available","token":"old"}"#))
        client.handle(try event(#"{"type":"undo_available","token":"current"}"#))
        client.undoLast(token: "old")
        XCTAssertEqual(client.hudUndoToken, "current")
        client.undoLast(token: "current")
        XCTAssertFalse(client.undoAvailable)
    }

    @MainActor
    func testUndoUnavailableClearsOldButtonWithoutTouchingPlan() throws {
        let client = EngineClient()
        client.handle(try event(#"{"type":"plan","steps":[{"index":1,"description":"查询时间","risk":"R0"}]}"#))
        client.handle(try event(#"{"type":"undo_available","token":"fixture"}"#))
        XCTAssertTrue(client.undoAvailable)

        client.handle(try event(#"{"type":"undo_unavailable"}"#))
        XCTAssertFalse(client.undoAvailable)
        XCTAssertEqual(client.actions.first?.description, "查询时间")
    }
}
