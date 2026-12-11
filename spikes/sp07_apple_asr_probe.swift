// 仅使用已安装的 SpeechAnalyzer 模型和本地测试音频。
import AVFoundation
import Darwin
import Foundation
import Speech

let locale = Locale(identifier: "zh_CN")
guard await SpeechTranscriber.installedLocales.contains(where: { $0.identifier == locale.identifier }) else {
    fatalError("未安装简体中文模型")
}
let format = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16_000,
                           channels: 1, interleaved: false)!
let block = 320
let adaptive = CommandLine.arguments[1] == "adaptive"
let silence = adaptive ? 7_200 : Int((Double(CommandLine.arguments[1]) ?? 0) * 16_000)
let shortQueries: Set<String> = ["现在几点", "还剩多少电", "当前音量多少", "今天星期几"]
let inputPaths = Array(CommandLine.arguments.dropFirst(2))
let clock = ContinuousClock()

func ms(_ value: Duration) -> Double {
    let pieces = value.components
    return Double(pieces.seconds) * 1000 + Double(pieces.attoseconds) / 1e15
}

actor PartialText {
    var text = ""

    func update(_ value: String) {
        text = value
    }

    func isCompleteQuery() -> Bool {
        shortQueries.contains(String(text.filter { $0.isLetter || $0.isNumber }))
    }
}

func probe(_ path: String) async throws -> [String: Any] {
    let transcriber = SpeechTranscriber(locale: locale, preset: .progressiveTranscription)
    let analyzer = SpeechAnalyzer(
        modules: [transcriber],
        options: .init(priority: .userInitiated, modelRetention: .processLifetime)
    )
    let setupStart = clock.now
    try await analyzer.prepareToAnalyze(in: format)
    let setup = ms(setupStart.duration(to: clock.now))
    let file = try AVAudioFile(forReading: URL(fileURLWithPath: path),
                              commonFormat: .pcmFormatInt16, interleaved: false)
    let length = Int(file.length)
    let audio = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(length))!
    try file.read(into: audio)
    let pcm = audio.int16ChannelData![0]

    let (stream, continuation) = AsyncStream.makeStream(of: AnalyzerInput.self)
    try await analyzer.start(inputSequence: stream)
    let partial = PartialText()
    let listener = Task {
        var committed = ""
        var lastFinal: ContinuousClock.Instant?
        for try await result in transcriber.results {
            let fragment = String(result.text.characters)
            if result.isFinal {
                committed += fragment
                lastFinal = clock.now
                await partial.update(committed)
            } else {
                await partial.update(committed + fragment)
            }
        }
        return (committed, lastFinal)
    }

    let start = clock.now
    let trueEnd = start.advanced(by: .seconds(Double(length) / 16_000))
    let oracle = silence == 0
    let maximum = oracle ? length : length + 16_000
    var heardVoice = false
    var lastVoice = 0
    var position = 0
    while position < maximum {
        let count = min(block, maximum - position)
        let buffer = AVAudioPCMBuffer(pcmFormat: format, frameCapacity: AVAudioFrameCount(count))!
        buffer.frameLength = AVAudioFrameCount(count)
        let output = buffer.int16ChannelData![0]
        var energy = 0.0
        for i in 0..<count {
            let value = position + i < length ? pcm[position + i] : 0
            output[i] = value
            let sample = Double(value) / 32_768
            energy += sample * sample
        }
        position += count
        try await clock.sleep(until: start.advanced(by: .seconds(Double(position) / 16_000)))
        continuation.yield(AnalyzerInput(buffer: buffer))
        if !oracle {
            if sqrt(energy / Double(count)) >= 0.003 {
                heardVoice = true
                lastVoice = position
            }
            let shortEndpoint: Bool
            if adaptive && position - lastVoice >= 3_200 {
                shortEndpoint = await partial.isCompleteQuery()
            } else {
                shortEndpoint = false
            }
            if heardVoice && (position - lastVoice >= silence || shortEndpoint) {
                break
            }
        }
    }
    let end = clock.now
    continuation.finish()
    try await analyzer.finalizeAndFinishThroughEndOfInput()
    let (text, final) = try await listener.value
    let done = max(end, final ?? clock.now)
    return [
        "name": URL(fileURLWithPath: path).deletingPathExtension().lastPathComponent,
        "text": text, "setup_ms": setup, "endpoint_ms": ms(trueEnd.duration(to: end)),
        "final_ms": ms(end.duration(to: done)), "end_to_final_ms": ms(trueEnd.duration(to: done)),
        "cutoff": position < length
    ]
}

for path in inputPaths {
    let row = try await probe(path)
    let body = try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys])
    print(String(decoding: body, as: UTF8.self))
    fflush(stdout)
}
