import AVFoundation
import Darwin
import Foundation
import Speech

var outputHandle = FileHandle.standardOutput

func emit(_ object: [String: Any], exitCode: Int32? = nil) {
    let data = try! JSONSerialization.data(withJSONObject: object, options: [.sortedKeys])
    outputHandle.write(data)
    outputHandle.write(Data("\n".utf8))
    if let exitCode {
        exit(exitCode)
    }
}

func fail(_ code: String, _ message: String) -> Never {
    emit(["ok": false, "code": code, "message": message], exitCode: 2)
    exit(2)
}

func normalizedStopText(_ text: String) -> String {
    let punctuation = CharacterSet.punctuationCharacters
        .union(.whitespacesAndNewlines)
    let cleaned = text.unicodeScalars
        .filter { !punctuation.contains($0) }
        .map(String.init)
        .joined()
        .lowercased()
    var candidate = cleaned
    for prefix in ["请", "语音助手", "大圣"] {
        candidate = candidate.replacingOccurrences(of: prefix, with: "")
    }
    candidate = candidate.replacingOccurrences(of: "一下", with: "")
    return candidate
}

func requestedStop(_ text: String) -> Bool {
    let candidate = normalizedStopText(text)
    let phrases = [
        "停", "停下", "停止", "取消", "别说了", "不用做了",
        "stop", "cancel"
    ]
    return phrases.contains(candidate)
}

func argumentValue(_ name: String, in arguments: [String]) -> String? {
    guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
        return nil
    }
    return arguments[index + 1]
}

func requestSpeechAuthorization() async -> SFSpeechRecognizerAuthorizationStatus {
    await withCheckedContinuation { continuation in
        SFSpeechRecognizer.requestAuthorization { status in
            continuation.resume(returning: status)
        }
    }
}

func requestMicrophoneAuthorization() async -> Bool {
    switch AVCaptureDevice.authorizationStatus(for: .audio) {
    case .authorized:
        return true
    case .notDetermined:
        return await withCheckedContinuation { continuation in
            AVCaptureDevice.requestAccess(for: .audio) { granted in
                continuation.resume(returning: granted)
            }
        }
    default:
        return false
    }
}

@MainActor
final class BargeInSession {
    private let recognizer: SFSpeechRecognizer
    private let timeout: TimeInterval
    private let launchIsActive: () -> Bool
    private lazy var engine = AVAudioEngine()
    private let request = SFSpeechAudioBufferRecognitionRequest()
    private var task: SFSpeechRecognitionTask?
    private var finished = false

    init(timeout: TimeInterval, launchIsActive: @escaping () -> Bool) {
        guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "zh-CN")) else {
            fail("SPEECH_RECOGNIZER_UNAVAILABLE", "中文语音识别不可用")
        }
        self.recognizer = recognizer
        self.timeout = timeout
        self.launchIsActive = launchIsActive
    }

    func start() throws -> Bool {
        guard recognizer.isAvailable else {
            throw NSError(
                domain: "dasheng.bargein",
                code: 1,
                userInfo: [NSLocalizedDescriptionKey: "语音识别当前不可用"]
            )
        }
        // 停止词只允许本机识别；系统不支持时，不能打开输入或提交本次识别。
        guard recognizer.supportsOnDeviceRecognition else {
            fail("SPEECH_ON_DEVICE_UNAVAILABLE", "当前设备无法在本机识别停止词，请用 Esc 或 HUD 停止朗读")
        }
        request.shouldReportPartialResults = true
        request.requiresOnDeviceRecognition = true
        request.addsPunctuation = false
        request.contextualStrings = ["停", "停下", "停止", "取消", "别说了", "不用做了"]
        request.taskHint = .dictation

        guard launchIsActive() else { return false }
        let input = engine.inputNode
        let format = input.outputFormat(forBus: 0)
        guard format.channelCount > 0 else {
            throw NSError(
                domain: "dasheng.bargein",
                code: 2,
                userInfo: [NSLocalizedDescriptionKey: "没有可用麦克风"]
            )
        }
        guard launchIsActive() else { return false }
        input.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, _ in
            self.request.append(buffer)
        }
        engine.prepare()
        // prepare 可能跨过播报结束，先验证这次的票再开启输入。
        guard launchIsActive() else {
            engine.stop()
            input.removeTap(onBus: 0)
            return false
        }
        try engine.start()
        guard launchIsActive() else {
            engine.stop()
            input.removeTap(onBus: 0)
            return false
        }

        task = recognizer.recognitionTask(with: request) { [weak self] result, error in
            let detected = result.map { requestedStop($0.bestTranscription.formattedString) } ?? false
            let failed = error != nil && result == nil
            DispatchQueue.main.async { [weak self] in
                if detected || failed {
                    self?.finish(detected: detected)
                }
            }
        }
        emit(["ok": true, "status": "ready", "on_device": request.requiresOnDeviceRecognition])
        watchLaunchTicket()
        DispatchQueue.main.asyncAfter(deadline: .now() + timeout) {
            self.finish(detected: false)
        }
        return true
    }

    func watchLaunchTicket() {
        guard !finished else { return }
        if !launchIsActive() {
            // 正常释放输入设备并结束识别，不能只等父端强制终止进程。
            finish(detected: false)
            return
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.025) { [weak self] in
            self?.watchLaunchTicket()
        }
    }

    func finish(detected: Bool) {
        guard !finished else {
            return
        }
        finished = true
        engine.stop()
        engine.inputNode.removeTap(onBus: 0)
        request.endAudio()
        task?.cancel()
        emit(
            ["ok": true, "detected": detected],
            exitCode: 0
        )
    }
}

@main
struct BargeInHelper {
    @MainActor
    static func main() async {
        let arguments = Array(CommandLine.arguments.dropFirst())
        let pidPath = argumentValue("--pid-file", in: arguments)
        if let pidPath {
            // 父进程预建文件。若本回合已结束，晚启动的监听进程不得重建它、不得打开麦克风。
            guard let handle = FileHandle(forWritingAtPath: pidPath) else { return }
            defer { try? handle.close() }
            // 开始准备前，把同一轮 PID 登记与父端撤票串行化。
            guard flock(handle.fileDescriptor, LOCK_EX) == 0,
                  FileManager.default.fileExists(atPath: pidPath) else { return }
            let pid = "\(ProcessInfo.processInfo.processIdentifier)\n"
            do { try handle.write(contentsOf: Data(pid.utf8)) } catch { return }
            guard FileManager.default.fileExists(atPath: pidPath) else { return }
        }
        if let outputPath = argumentValue("--output", in: arguments) {
            if pidPath == nil {
                FileManager.default.createFile(atPath: outputPath, contents: nil)
            }
            guard let handle = FileHandle(forWritingAtPath: outputPath) else {
                if pidPath != nil { return }
                fail("OUTPUT_UNAVAILABLE", "无法写入实时监听结果")
            }
            outputHandle = handle
        }
        let authorizedOnly = arguments.contains("--authorized-only")
        let speechStatus: SFSpeechRecognizerAuthorizationStatus
        if authorizedOnly {
            speechStatus = SFSpeechRecognizer.authorizationStatus()
        } else {
            speechStatus = await requestSpeechAuthorization()
        }
        guard speechStatus == .authorized else {
            fail("SPEECH_RECOGNITION_PERMISSION_MISSING", "需要语音识别权限")
        }
        let microphoneAuthorized: Bool
        if authorizedOnly {
            microphoneAuthorized = AVCaptureDevice.authorizationStatus(for: .audio) == .authorized
        } else {
            microphoneAuthorized = await requestMicrophoneAuthorization()
        }
        guard microphoneAuthorized else {
            fail("MICROPHONE_PERMISSION_MISSING", "需要麦克风权限")
        }

        if let pidPath, !FileManager.default.fileExists(atPath: pidPath) { return }

        let timeout = Double(argumentValue("--timeout", in: arguments) ?? "15") ?? 15
        let session = BargeInSession(timeout: max(1, timeout)) {
            guard let pidPath else { return true }
            return FileManager.default.fileExists(atPath: pidPath)
        }
        do {
            guard try session.start() else { return }
        } catch {
            fail("BARGE_IN_START_FAILED", "无法启动实时监听")
        }
        await withCheckedContinuation { (_: CheckedContinuation<Void, Never>) in }
    }
}
