import Combine
import Foundation

@MainActor
final class EngineClient: ObservableObject {
    @Published var status: AgentStatus = .idle
    @Published var engineReady = false
    @Published var transcript = ""
    @Published var reply = ""
    @Published var errorMessage: String?
    @Published var microphoneActive = false
    @Published var isMuted = false
    @Published var autoHideDuringScreenShare = true

    private var process: Process?
    private var inputPipe: Pipe?
    private var outputPipe: Pipe?
    private var errorPipe: Pipe?
    private var outputBuffer = Data()
    private var errorBuffer = Data()
    private var shouldStop = false

    func start() {
        guard process == nil else {
            return
        }
        guard let launch = EngineLocator.resolve() else {
            status = .error
            errorMessage = "找不到 Python engine。开发模式请在项目根目录运行，或设置 DASHENG_ENGINE_EXECUTABLE。"
            return
        }

        let process = Process()
        let inputPipe = Pipe()
        let outputPipe = Pipe()
        let errorPipe = Pipe()
        process.executableURL = launch.executable
        process.arguments = launch.arguments
        process.currentDirectoryURL = launch.workingDirectory
        process.standardInput = inputPipe
        process.standardOutput = outputPipe
        process.standardError = errorPipe

        var environment = ProcessInfo.processInfo.environment
        if let resourceRoot = launch.resourceRoot?.path {
            environment["DASHENG_RESOURCE_ROOT"] = resourceRoot
        }
        process.environment = environment

        outputPipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else {
                return
            }
            Task { @MainActor in
                self?.consumeOutput(data)
            }
        }
        errorPipe.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else {
                return
            }
            Task { @MainActor in
                self?.consumeError(data)
            }
        }
        process.terminationHandler = { [weak self] terminated in
            Task { @MainActor in
                self?.handleTermination(terminated)
            }
        }

        do {
            try process.run()
        } catch {
            status = .error
            errorMessage = "无法启动语音引擎：\(error.localizedDescription)"
            return
        }

        self.process = process
        self.inputPipe = inputPipe
        self.outputPipe = outputPipe
        self.errorPipe = errorPipe
        shouldStop = false
        status = .thinking
        errorMessage = nil
    }

    func stop() {
        shouldStop = true
        send(type: "shutdown")
        outputPipe?.fileHandleForReading.readabilityHandler = nil
        errorPipe?.fileHandleForReading.readabilityHandler = nil
        process?.terminate()
        process = nil
        inputPipe = nil
        outputPipe = nil
        errorPipe = nil
        engineReady = false
        microphoneActive = false
        status = .idle
    }

    func restart() {
        stop()
        start()
    }

    func startRecording() {
        errorMessage = nil
        send(type: "start_recording")
    }

    func stopRecording() {
        send(type: "stop_recording")
    }

    func abort() {
        send(type: "abort")
        microphoneActive = false
        status = .idle
    }

    func submit(_ text: String) {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            return
        }
        send(type: "submit_text", text: trimmed)
    }

    func toggleMute() {
        isMuted.toggle()
        send(type: "set_muted", value: isMuted)
    }

    func toggleAutoHideDuringScreenShare() {
        autoHideDuringScreenShare.toggle()
    }

    func pauseMicrophone(seconds: Int?) {
        send(type: "pause_microphone", seconds: seconds)
        status = .paused
        microphoneActive = false
    }

    func resumeMicrophone() {
        send(type: "resume_microphone")
        status = .idle
    }

    func requestPermissionStatus() {
        send(type: "request_permission_status")
    }

    private func send(
        type: String,
        text: String? = nil,
        value: Bool? = nil,
        seconds: Int? = nil
    ) {
        guard let inputPipe else {
            return
        }
        let command = EngineCommand(
            type: type,
            text: text,
            value: value,
            seconds: seconds
        )
        guard let data = try? JSONEncoder().encode(command) else {
            return
        }
        var line = data
        line.append(0x0A)
        inputPipe.fileHandleForWriting.write(line)
    }

    private func consumeOutput(_ data: Data) {
        outputBuffer.append(data)
        while let newline = outputBuffer.firstIndex(of: 0x0A) {
            let line = outputBuffer[..<newline]
            outputBuffer.removeSubrange(...newline)
            guard !line.isEmpty else {
                continue
            }
            do {
                let event = try JSONDecoder().decode(EngineEvent.self, from: Data(line))
                handle(event)
            } catch {
                errorMessage = "语音引擎事件格式错误"
            }
        }
    }

    private func consumeError(_ data: Data) {
        errorBuffer.append(data)
        while let newline = errorBuffer.firstIndex(of: 0x0A) {
            let line = errorBuffer[..<newline]
            errorBuffer.removeSubrange(...newline)
            if let text = String(data: Data(line), encoding: .utf8),
               !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty {
                errorMessage = text
            }
        }
    }

    private func handle(_ event: EngineEvent) {
        switch event.type {
        case "engine_ready":
            engineReady = true
            status = .idle
            errorMessage = nil
        case "state":
            if let raw = event.value, let next = AgentStatus(rawValue: raw) {
                status = next
            }
        case "recording":
            microphoneActive = event.active == true
            if event.active == true {
                transcript = ""
                reply = ""
                status = .listening
            }
        case "transcribing":
            if event.active == true {
                status = .thinking
            }
        case "transcript":
            transcript = event.text ?? ""
        case "assistant_reply":
            reply = event.text ?? ""
        case "muted":
            isMuted = event.active ?? isMuted
        case "microphone_paused":
            if event.duration == 0 {
                status = .idle
            } else {
                status = .paused
            }
        case "error":
            status = .error
            errorMessage = event.message ?? event.code ?? "语音引擎错误"
        case "engine_stopped":
            engineReady = false
            if !shouldStop {
                status = .error
                errorMessage = "语音引擎已停止"
            }
        default:
            break
        }
    }

    private func handleTermination(_ terminated: Process) {
        guard process === terminated else {
            return
        }
        process = nil
        engineReady = false
        microphoneActive = false
        if !shouldStop {
            status = .error
            errorMessage = "语音引擎意外退出，退出码 \(terminated.terminationStatus)"
        }
    }
}

struct EngineLaunch {
    let executable: URL
    let arguments: [String]
    let workingDirectory: URL
    let resourceRoot: URL?
}

enum EngineLocator {
    static func resolve() -> EngineLaunch? {
        let environment = ProcessInfo.processInfo.environment
        if let rawExecutable = environment["DASHENG_ENGINE_EXECUTABLE"],
           !rawExecutable.isEmpty {
            let executable = URL(fileURLWithPath: rawExecutable)
            let workingDirectory = URL(
                fileURLWithPath: environment["DASHENG_PROJECT_ROOT"]
                    ?? FileManager.default.currentDirectoryPath
            )
            return EngineLaunch(
                executable: executable,
                arguments: [],
                workingDirectory: workingDirectory,
                resourceRoot: environment["DASHENG_RESOURCE_ROOT"].map {
                    URL(fileURLWithPath: $0)
                }
            )
        }

        if let resourceURL = Bundle.main.resourceURL {
            let bundled = resourceURL.appendingPathComponent("engine/dasheng-engine")
            if FileManager.default.isExecutableFile(atPath: bundled.path) {
                return EngineLaunch(
                    executable: bundled,
                    arguments: [],
                    workingDirectory: resourceURL,
                    resourceRoot: resourceURL
                )
            }
        }

        let sourceFile = URL(fileURLWithPath: #filePath)
        let candidates = [
            environment["DASHENG_PROJECT_ROOT"].map {
                URL(fileURLWithPath: $0)
            },
            URL(fileURLWithPath: FileManager.default.currentDirectoryPath),
            sourceFile.deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent()
                .deletingLastPathComponent(),
        ].compactMap { $0 }

        for candidate in candidates {
            let engineScript = candidate.appendingPathComponent("app_engine.py")
            let python = candidate.appendingPathComponent(".venv/bin/python")
            if FileManager.default.fileExists(atPath: engineScript.path),
               FileManager.default.isExecutableFile(atPath: python.path) {
                return EngineLaunch(
                    executable: python,
                    arguments: [engineScript.path],
                    workingDirectory: candidate,
                    resourceRoot: nil
                )
            }
        }
        return nil
    }
}
