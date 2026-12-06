import Foundation

struct HUDOrbSettings: Decodable, Equatable {
    struct Orb: Decodable, Equatable {
        let quality: String
        let pixelRatio: Double
        let transparent: Bool
        let backgroundAlpha: Double
        let backgroundColor: String
        let enableOrbitControls: Bool
        let intensity: Double
        let glow: Double
        let scale: Double
        let rotationSpeed: Double
        let density: Double
        let flowSpeed: Double
        let responseCurve: Double
        let audioGain: Double
        let particleSize: Double
        let particleSpread: Double
        let particleMotion: Double
        let particleAlpha: Double
        let shellOpacity: Double
        let shellDisplacement: Double
        let patternScale: Double
        let patternStrength: Double
        let patternSpeed: Double
        let coreScale: Double
        let coreIntensity: Double
        let ringOpacity: Double
        let ringScale: Double
        let ringPulse: Double
        let ringSpeed: Double
        let particleCount: Int
        let gpuPartyResolution: Int
        let gpuPartyPointSize: Double
        let gpuPartyOpacity: Double
        let gpuPartyShapeSmooth: Double
    }

    struct StatePreset: Decodable, Equatable {
        let shape: String
        let speed: Double
        let curlFreq: Double
        let frequencyResponse: Double
    }

    struct Point3D: Decodable, Equatable {
        let x: Double
        let y: Double
        let z: Double
    }

    struct Environment: Decodable, Equatable {
        let topColor: String
        let bottomColor: String
        let glowColor: String
        let glowOpacity: Double
        let glowX: Double
        let glowY: Double
        let glowSize: Double
        let uiGlassOpacity: Double
        let uiBlur: Double
    }

    let version: Int
    let savedAt: String
    let orb: Orb
    let gpuParty: [String: StatePreset]
    let camera: [String: Point3D]
    let environment: Environment

    func preset(for phase: HUDOrbPhase) -> StatePreset {
        gpuParty[phase.settingsKey] ?? HUDOrbSettings.fallback.gpuParty["speaking"]!
    }

    func cameraPosition(for phase: HUDOrbPhase) -> Point3D {
        camera[phase.settingsKey] ?? HUDOrbSettings.fallback.camera["speaking"]!
    }

    static let bundled: HUDOrbSettings = {
        do {
            return try loadBundled()
        } catch {
            assertionFailure("无法加载 HUDOrbSettings.json：\(error)")
            return fallback
        }
    }()

    static func loadBundled() throws -> HUDOrbSettings {
        let sourceSibling = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .appendingPathComponent("../../Resources/HUDOrbSettings.json")
            .standardizedFileURL
        let candidates = [
            Bundle.main.url(
                forResource: "HUDOrbSettings",
                withExtension: "json"
            ),
            sourceSibling,
        ].compactMap { $0 }

        guard let url = candidates.first(where: {
            FileManager.default.fileExists(atPath: $0.path)
        }) else {
            throw CocoaError(.fileNoSuchFile)
        }
        return try JSONDecoder().decode(
            HUDOrbSettings.self,
            from: Data(contentsOf: url)
        )
    }

    static let fallback = HUDOrbSettings(
        version: 1,
        savedAt: "",
        orb: Orb(
            quality: "auto",
            pixelRatio: 1,
            transparent: false,
            backgroundAlpha: 0,
            backgroundColor: "#020611",
            enableOrbitControls: true,
            intensity: 0.21,
            glow: 0.72,
            scale: 1,
            rotationSpeed: 0,
            density: 0.78,
            flowSpeed: 1,
            responseCurve: 1.35,
            audioGain: 1,
            particleSize: 0.66,
            particleSpread: 1.34,
            particleMotion: 0.62,
            particleAlpha: 0.78,
            shellOpacity: 0.67,
            shellDisplacement: 0.35,
            patternScale: 1,
            patternStrength: 0.64,
            patternSpeed: 0.72,
            coreScale: 1,
            coreIntensity: 0.68,
            ringOpacity: 0.34,
            ringScale: 1,
            ringPulse: 1,
            ringSpeed: 0.62,
            particleCount: 1800,
            gpuPartyResolution: 64,
            gpuPartyPointSize: 2,
            gpuPartyOpacity: 1,
            gpuPartyShapeSmooth: 14
        ),
        gpuParty: [
            "idle": StatePreset(
                shape: "sphere",
                speed: 0.55,
                curlFreq: 0.04,
                frequencyResponse: 20
            ),
            "listening": StatePreset(
                shape: "torus",
                speed: 0.72,
                curlFreq: 0.1,
                frequencyResponse: 8
            ),
            "thinking": StatePreset(
                shape: "disc",
                speed: 0.7,
                curlFreq: 0.12,
                frequencyResponse: 20
            ),
            "speaking": StatePreset(
                shape: "torus",
                speed: 0.66,
                curlFreq: 0.1,
                frequencyResponse: 18
            ),
        ],
        camera: [
            "idle": Point3D(x: 2.048, y: -0.012, z: -5.852),
            "listening": Point3D(x: 2.048, y: -0.012, z: -5.852),
            "thinking": Point3D(x: 2.57, y: 0.07, z: -5.64),
            "speaking": Point3D(x: 2.57, y: 0.07, z: -5.64),
        ],
        environment: Environment(
            topColor: "#060a12",
            bottomColor: "#09101a",
            glowColor: "#294c70",
            glowOpacity: 0.14,
            glowX: 50,
            glowY: 45,
            glowSize: 48,
            uiGlassOpacity: 0.62,
            uiBlur: 18
        )
    )
}
