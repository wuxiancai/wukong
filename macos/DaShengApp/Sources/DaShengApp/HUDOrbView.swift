import SwiftUI

enum HUDOrbPhase: Equatable {
    case idle
    case listening
    case recognizing
    case thinking
    case speaking
    case error

    var settingsKey: String {
        switch self {
        case .idle:
            return "idle"
        case .listening:
            return "listening"
        case .recognizing:
            return "thinking"
        case .thinking:
            return "thinking"
        case .speaking:
            return "speaking"
        case .error:
            return "speaking"
        }
    }

    func title(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .idle:
                return "Idle"
            case .listening:
                return "Listening"
            case .recognizing:
                return "Recognizing"
            case .thinking:
                return "Thinking"
            case .speaking:
                return "Speaking"
            case .error:
                return "Error"
            }
        }
        switch self {
        case .idle:
            return "空闲"
        case .listening:
            return "正在聆听"
        case .recognizing:
            return "正在识别"
        case .thinking:
            return "思考中"
        case .speaking:
            return "正在回答"
        case .error:
            return "发生错误"
        }
    }

    func prompt(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .idle:
                return "Click the orb to start speaking"
            case .listening:
                return "Listening to your voice"
            case .recognizing:
                return "Recognizing speech"
            case .thinking:
                return "Working on your request"
            case .speaking:
                return "Responding now"
            case .error:
                return "Check the message below"
            }
        }
        switch self {
        case .idle:
            return "点击球体开始说话"
        case .listening:
            return "正在听取你的声音"
        case .recognizing:
            return "正在识别语音"
        case .thinking:
            return "正在处理你的请求"
        case .speaking:
            return "正在为你回答"
        case .error:
            return "请查看下方提示"
        }
    }
}

struct HUDOrbView: View {
    let phase: HUDOrbPhase
    let audioLevel: Double
    let isHovered: Bool
    let settings: HUDOrbSettings

    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var previousPhase: HUDOrbPhase
    @State private var phaseStartedAt = Date()

    private let flowParticles: [OrbParticle]
    private let ringParticles: [OrbParticle]

    init(
        phase: HUDOrbPhase,
        audioLevel: Double,
        isHovered: Bool,
        settings: HUDOrbSettings = .bundled
    ) {
        self.phase = phase
        self.audioLevel = min(1, max(0, audioLevel))
        self.isHovered = isHovered
        self.settings = settings
        _previousPhase = State(initialValue: phase)

        let flowCount = min(4_000, max(256, settings.orb.particleCount))
        flowParticles = OrbParticle.make(count: flowCount, seed: 0x51A7)

        let ringCount = min(
            3_200,
            max(256, settings.orb.gpuPartyResolution
                * settings.orb.gpuPartyResolution / 2)
        )
        ringParticles = OrbParticle.make(count: ringCount, seed: 0xA20B)
    }

    var body: some View {
        TimelineView(
            .animation(
                minimumInterval: reduceMotion
                    ? 1.0 / 8.0
                    : preferredFrameInterval,
                paused: reduceMotion
            )
        ) { timeline in
            Canvas(opaque: false, colorMode: .linear, rendersAsynchronously: true) {
                context,
                size in
                let transition = phase == previousPhase || reduceMotion
                    ? 1
                    : min(
                        1,
                        timeline.date.timeIntervalSince(phaseStartedAt)
                            / transitionDuration
                    )
                let profile = OrbProfile.mix(
                    from: profile(for: previousPhase),
                    to: profile(for: phase),
                    progress: smoothStep(transition)
                )
                draw(
                    context: &context,
                    size: size,
                    time: reduceMotion
                        ? 18.0
                        : timeline.date.timeIntervalSinceReferenceDate,
                    profile: profile
                )
            }
        }
        .onChange(of: phase) { oldPhase, _ in
            previousPhase = oldPhase
            phaseStartedAt = Date()
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(phase.title(language: AppLanguageStore.shared.language))
    }

    private func draw(
        context: inout GraphicsContext,
        size: CGSize,
        time: TimeInterval,
        profile: OrbProfile
    ) {
        let baseRadius = min(size.width, size.height) * 0.39
        let camera = settings.cameraPosition(for: phase)
        let cameraScale = min(
            1.08,
            max(0.92, 6.0 / max(1, abs(camera.z)))
        )
        let radius = baseRadius * settings.orb.scale * cameraScale
        guard radius > 1 else {
            return
        }
        let center = CGPoint(x: size.width * 0.5, y: size.height * 0.48)
        let hoverGain = isHovered ? 1.08 : 1
        let glowColor = hudColor(settings.environment.glowColor)
        let glowCenter = CGPoint(
            x: center.x + CGFloat(
                settings.environment.glowX / 100 - 0.5
            ) * radius * 0.30,
            y: center.y + CGFloat(
                settings.environment.glowY / 100 - 0.5
            ) * radius * 0.30
        )

        let glowRadius = radius
            * (1.04 + settings.environment.glowSize / 170)
            * hoverGain
        context.fill(
            Path(
                ellipseIn: CGRect(
                    x: center.x - glowRadius,
                    y: center.y - glowRadius,
                    width: glowRadius * 2,
                    height: glowRadius * 2
                )
            ),
            with: .radialGradient(
                Gradient(colors: [
                    glowColor.opacity(
                        settings.environment.glowOpacity
                            * (0.85 + profile.brightness * 0.25)
                    ),
                    .clear,
                ]),
                center: glowCenter,
                startRadius: radius * 0.35,
                endRadius: glowRadius
            )
        )

        let sphereRect = CGRect(
            x: center.x - radius,
            y: center.y - radius,
            width: radius * 2,
            height: radius * 2
        )
        context.fill(
            Path(ellipseIn: sphereRect),
            with: .radialGradient(
                Gradient(colors: [
                    hudColor(settings.environment.topColor)
                        .opacity(0.90),
                    hudColor(settings.environment.bottomColor)
                        .opacity(0.84),
                    glowColor.opacity(0.22),
                ]),
                center: CGPoint(
                    x: center.x - radius * 0.23,
                    y: center.y - radius * 0.28
                ),
                startRadius: 0,
                endRadius: radius * 1.08
            )
        )

        var interior = context
        interior.clip(to: Path(ellipseIn: sphereRect))
        drawShellPatterns(
            context: &interior,
            center: center,
            radius: radius,
            time: time,
            profile: profile
        )
        drawParticles(
            context: &interior,
            particles: flowParticles,
            center: center,
            radius: radius,
            time: time,
            profile: profile,
            secondary: false
        )
        drawParticles(
            context: &interior,
            particles: ringParticles,
            center: center,
            radius: radius,
            time: time,
            profile: profile,
            secondary: true
        )

        context.blendMode = .plusLighter
        let coreRadius = max(
            3,
            radius * 0.07 * settings.orb.coreScale
        ) * profile.coreScale
        let pulse = 1 + 0.06 * sin(time * 2.1)
        context.fill(
            Path(
                ellipseIn: CGRect(
                    x: center.x - coreRadius * 3.4,
                    y: center.y - coreRadius * 3.4,
                    width: coreRadius * 6.8,
                    height: coreRadius * 6.8
                )
            ),
            with: .radialGradient(
                Gradient(colors: [
                    profile.color.opacity(0.18),
                    .white.opacity(0.06),
                    .clear,
                ]),
                center: center,
                startRadius: 0,
                endRadius: coreRadius * 3.4
            )
        )
        context.fill(
            Path(
                ellipseIn: CGRect(
                    x: center.x - coreRadius * pulse,
                    y: center.y - coreRadius * pulse,
                    width: coreRadius * pulse * 2,
                    height: coreRadius * pulse * 2
                )
            ),
            with: .radialGradient(
                Gradient(colors: [
                    .white.opacity(
                        min(1, settings.orb.coreIntensity * profile.core)
                    ),
                    profile.color.opacity(0.35),
                    .clear,
                ]),
                center: center,
                startRadius: 0,
                endRadius: coreRadius * 2.4
            )
        )

        drawRim(
            context: &context,
            center: center,
            radius: radius,
            profile: profile,
            time: time
        )
        context.blendMode = .normal
    }

    private func drawShellPatterns(
        context: inout GraphicsContext,
        center: CGPoint,
        radius: CGFloat,
        time: TimeInterval,
        profile: OrbProfile
    ) {
        let opacity = settings.orb.shellOpacity
            * settings.orb.patternStrength
            * profile.shell
        guard opacity > 0.01 else {
            return
        }

        context.blendMode = .plusLighter
        for band in 0..<3 {
            let lane = (Double(band) - 1) * 0.31
            let phase = time
                * settings.orb.patternSpeed
                    * (0.12 + Double(band) * 0.035)
                + Double(band) * 1.7
            var path = Path()
            for step in 0...36 {
                let progress = Double(step) / 36
                let x = (progress * 2 - 1) * 0.90
                let taper = 1 - pow(abs(x), 5)
                let tilt = (Double(band) - 1) * 0.20
                    + sin(phase * 0.7) * 0.06
                let y = lane * taper
                    + x * tilt
                    + sin(progress * .pi * 2 + phase) * 0.075 * taper
                    + sin(progress * .pi * 4 - phase * 0.68)
                        * 0.026 * taper
                let point = CGPoint(
                    x: center.x + CGFloat(x) * radius,
                    y: center.y + CGFloat(y) * radius
                )
                if step == 0 {
                    path.move(to: point)
                } else {
                    path.addLine(to: point)
                }
            }
            let shading = GraphicsContext.Shading.linearGradient(
                Gradient(colors: [
                    profile.color.opacity(opacity * 0.12),
                    profile.color.opacity(opacity * 0.30),
                    profile.rimColor.opacity(opacity * 0.14),
                ]),
                startPoint: CGPoint(
                    x: center.x - radius,
                    y: center.y
                ),
                endPoint: CGPoint(
                    x: center.x + radius,
                    y: center.y
                )
            )
            context.stroke(
                path,
                with: .color(profile.color.opacity(opacity * 0.07)),
                lineWidth: 7
            )
            context.stroke(
                path,
                with: shading,
                lineWidth: 0.9
            )
        }
        context.blendMode = .normal
    }

    private func drawParticles(
        context: inout GraphicsContext,
        particles: [OrbParticle],
        center: CGPoint,
        radius: CGFloat,
        time: TimeInterval,
        profile: OrbProfile,
        secondary: Bool
    ) {
        let preset = settings.preset(for: phase)
        let responsePower = max(
            0.35,
            1.6 - preset.frequencyResponse / 20
        )
        let audio = phase == .listening
            ? pow(audioLevel, responsePower)
                * settings.orb.audioGain
            : 0
        let speed = time * settings.orb.flowSpeed * preset.speed
        let profileWeight = secondary
            ? max(0.14, profile.ringWeight)
            : max(0.42, profile.sphereWeight)
        let visibleParticleCount = secondary
            ? max(
                256,
                Int(
                    Double(particles.count)
                        * settings.orb.gpuPartyOpacity
                )
            )
            : max(
                256,
                Int(Double(particles.count) * settings.orb.density)
            )
        let count = min(
            particles.count,
            max(
                256,
                Int(Double(visibleParticleCount) * profileWeight)
            )
        )
        let pointScale = secondary
            ? settings.orb.gpuPartyPointSize * 0.42
            : settings.orb.particleSize * 0.62
        let alpha = settings.orb.particleAlpha
            * profile.brightness
            * (secondary ? settings.orb.gpuPartyOpacity : 1)

        context.blendMode = .plusLighter
        var paths = Array(repeating: Path(), count: 15)
        for index in 0..<count {
            let particle = particles[index]
            let motion = target(
                for: particle,
                time: speed,
                preset: preset,
                profile: profile,
                audio: audio
            )
            let perspective = 1.0 + Double(motion.z) * 0.16
            let x = center.x + CGFloat(motion.x * perspective) * radius
            let y = center.y + CGFloat(motion.y * perspective) * radius
            let depthAlpha = 0.42 + 0.58 * (Double(motion.z) + 1) * 0.5
            let twinkle = 0.35 + 0.65 * pow(
                0.5 + 0.5 * sin(
                    speed * 1.35
                        + particle.phase
                        + Double(motion.x) * 3.2
                ),
                3
            )
            let finalAlpha = min(
                0.98,
                alpha * depthAlpha * twinkle
                    + (secondary ? audio * 0.22 : audio * 0.12)
            )
            let size = max(
                0.55,
                pointScale
                    * (0.78 + 1.15 * twinkle)
                    * (1 + Double(motion.z) * 0.18)
                    * (1 + audio * 0.55)
            )
            let colorIndex = index.isMultiple(of: 7)
                ? 1
                : index.isMultiple(of: 11) ? 2 : 0
            let alphaIndex = min(4, max(0, Int(finalAlpha * 5)))
            paths[colorIndex * 5 + alphaIndex].addEllipse(
                in: CGRect(
                    x: x - size * 0.5,
                    y: y - size * 0.5,
                    width: size,
                    height: size
                )
            )
        }
        let colors = [profile.color, Color.white, profile.rimColor]
        for colorIndex in 0..<3 {
            for alphaIndex in 0..<5 {
                let path = paths[colorIndex * 5 + alphaIndex]
                guard !path.isEmpty else {
                    continue
                }
                context.fill(
                    path,
                    with: .color(
                        colors[colorIndex].opacity(
                            0.12 + Double(alphaIndex) * 0.18
                        )
                    )
                )
            }
        }
        context.blendMode = .normal
    }

    private func target(
        for particle: OrbParticle,
        time: TimeInterval,
        preset: HUDOrbSettings.StatePreset,
        profile: OrbProfile,
        audio: Double
    ) -> Vector3 {
        let rotation = time * (0.08 + preset.speed * 0.06)
            + settings.orb.rotationSpeed * 3
        let sphere = particle.sphere.rotatedY(rotation)

        let ringAngle = particle.ringAngle + time * 0.34 + 0.18
        let tube = particle.ringTube + time * preset.curlFreq * 2.8
        let major = particle.ringRadius
            * settings.orb.ringScale
            * (1 + audio * 0.12)
        let ring = Vector3(
            x: cos(ringAngle) * major,
            y: sin(ringAngle) * major * 0.48
                + sin(tube) * 0.18,
            z: sin(ringAngle) * 0.28 + cos(tube) * 0.16
        )

        let discAngle = particle.discAngle
            + time * 0.38
            + particle.discRadius * 2.6
        let disc = Vector3(
            x: cos(discAngle) * particle.discRadius,
            y: sin(discAngle) * particle.discRadius * 0.74,
            z: particle.discDepth * 0.18
        )

        var mixed = sphere * profile.sphereWeight
            + ring * profile.ringWeight
            + disc * profile.discWeight
        let converge = 1 - profile.convergence * 0.42
        mixed = mixed * converge

        let wander = settings.orb.particleMotion
            * profile.turbulence
            * particle.wander
            * 0.045
        mixed.x += wander * sin(
            mixed.y * 5.2 + time * 0.83 + particle.phase
        )
        mixed.y += wander * cos(
            mixed.z * 4.8 - time * 0.72 + particle.phase2
        )
        mixed.z += wander * sin(
            mixed.x * 5.7 + time * 0.67 + particle.phase2 * 0.8
        )

        let spread = settings.orb.particleSpread
        return Vector3(
            x: mixed.x * Double(spread),
            y: mixed.y * Double(spread),
            z: mixed.z * Double(spread)
        )
    }

    private func drawRim(
        context: inout GraphicsContext,
        center: CGPoint,
        radius: CGFloat,
        profile: OrbProfile,
        time: TimeInterval
    ) {
        let arcs: [(Double, Double, Double, CGFloat)] = [
            (-2.45, -1.52, 0.54, 1.8),
            (0.28, 1.18, 0.31, 1.2),
            (1.84, 2.12, 0.22, 0.8),
        ]
        for (start, end, opacity, width) in arcs {
            var path = Path()
            path.addArc(
                center: center,
                radius: radius - 1,
                startAngle: .radians(start),
                endAngle: .radians(end),
                clockwise: false
            )
            context.stroke(
                path,
                with: .color(
                    profile.rimColor.opacity(
                        opacity * settings.orb.shellOpacity
                    )
                ),
                lineWidth: width
            )
        }

        let highlight = Vector3(
            x: -0.67,
            y: -0.57,
            z: sin(time * 0.18) * 0.05
        )
        context.fill(
            Path(
                ellipseIn: CGRect(
                    x: center.x + CGFloat(highlight.x) * radius - 9,
                    y: center.y + CGFloat(highlight.y) * radius - 5,
                    width: 18,
                    height: 10
                )
            ),
            with: .radialGradient(
                Gradient(colors: [
                    .white.opacity(0.22 * settings.orb.glow),
                    .clear,
                ]),
                center: CGPoint(
                    x: center.x + CGFloat(highlight.x) * radius,
                    y: center.y + CGFloat(highlight.y) * radius
                ),
                startRadius: 0,
                endRadius: 12
            )
        )
    }

    private func profile(for phase: HUDOrbPhase) -> OrbProfile {
        let preset = settings.preset(for: phase)
        let shapeWeights: (Double, Double, Double)
        switch preset.shape {
        case "torus":
            shapeWeights = (0.16, 1, 0)
        case "disc":
            shapeWeights = (0.12, 0.15, 0.9)
        default:
            shapeWeights = (1, 0.08, 0)
        }

        let overlay: (convergence: Double, turbulence: Double,
            brightness: Double, core: Double, color: Color,
            rim: Color)
        switch phase {
        case .idle:
            overlay = (
                0,
                0.38,
                0.82,
                0.72,
                Color(red: 0.30, green: 0.82, blue: 1),
                Color(red: 0.65, green: 0.94, blue: 1)
            )
        case .listening:
            overlay = (
                0,
                0.84,
                1.18,
                1.05,
                Color(red: 0.28, green: 0.93, blue: 0.92),
                Color(red: 0.76, green: 1, blue: 0.97)
            )
        case .recognizing:
            overlay = (
                0.74,
                0.48,
                1.02,
                0.96,
                Color(red: 0.38, green: 0.68, blue: 1),
                Color(red: 0.54, green: 0.86, blue: 1)
            )
        case .thinking:
            overlay = (
                0.12,
                0.72,
                0.96,
                0.90,
                Color(red: 0.22, green: 0.78, blue: 0.95),
                Color(red: 0.69, green: 0.54, blue: 1)
            )
        case .speaking:
            overlay = (
                0,
                0.94,
                1.10,
                1.12,
                Color(red: 0.54, green: 0.72, blue: 1),
                Color(red: 0.42, green: 0.91, blue: 1)
            )
        case .error:
            overlay = (
                0.18,
                1.35,
                0.48,
                0.46,
                Color(red: 0.92, green: 0.48, blue: 0.42),
                Color(red: 1, green: 0.69, blue: 0.35)
            )
        }

        let intensity = settings.orb.intensity
            * (isHovered ? 1.08 : 1)
        return OrbProfile(
            sphereWeight: shapeWeights.0,
            ringWeight: shapeWeights.1,
            discWeight: shapeWeights.2,
            convergence: overlay.convergence,
            turbulence: overlay.turbulence,
            brightness: overlay.brightness * intensity,
            shell: settings.orb.shellOpacity,
            core: overlay.core * settings.orb.coreIntensity,
            coreScale: settings.orb.ringPulse,
            color: overlay.color,
            rimColor: overlay.rim
        )
    }

    private func smoothStep(_ value: Double) -> Double {
        let t = min(1, max(0, value))
        return t * t * (3 - 2 * t)
    }

    private var preferredFrameInterval: Double {
        switch phase {
        case .idle, .error:
            return 1.0 / 20.0
        case .listening, .recognizing, .thinking, .speaking:
            return 1.0 / 30.0
        }
    }

    private var transitionDuration: Double {
        min(0.85, max(0.18, settings.orb.gpuPartyShapeSmooth / 32 + 0.18))
    }

    private func hudColor(_ hex: String) -> Color {
        let trimmed = hex.trimmingCharacters(
            in: CharacterSet(charactersIn: "#")
        )
        guard trimmed.count == 6,
              let value = UInt64(trimmed, radix: 16) else {
            return Color(red: 0.02, green: 0.04, blue: 0.08)
        }
        return Color(
            red: Double((value >> 16) & 0xFF) / 255,
            green: Double((value >> 8) & 0xFF) / 255,
            blue: Double(value & 0xFF) / 255
        )
    }
}

private struct OrbProfile {
    let sphereWeight: Double
    let ringWeight: Double
    let discWeight: Double
    let convergence: Double
    let turbulence: Double
    let brightness: Double
    let shell: Double
    let core: Double
    let coreScale: Double
    let color: Color
    let rimColor: Color

    static func mix(
        from: OrbProfile,
        to: OrbProfile,
        progress: Double
    ) -> OrbProfile {
        let t = min(1, max(0, progress))
        func value(_ a: Double, _ b: Double) -> Double {
            a + (b - a) * t
        }
        return OrbProfile(
            sphereWeight: value(from.sphereWeight, to.sphereWeight),
            ringWeight: value(from.ringWeight, to.ringWeight),
            discWeight: value(from.discWeight, to.discWeight),
            convergence: value(from.convergence, to.convergence),
            turbulence: value(from.turbulence, to.turbulence),
            brightness: value(from.brightness, to.brightness),
            shell: value(from.shell, to.shell),
            core: value(from.core, to.core),
            coreScale: value(from.coreScale, to.coreScale),
            color: t < 0.5 ? from.color : to.color,
            rimColor: t < 0.5 ? from.rimColor : to.rimColor
        )
    }
}

private struct OrbParticle {
    let sphere: Vector3
    let ringAngle: Double
    let ringTube: Double
    let ringRadius: Double
    let discAngle: Double
    let discRadius: Double
    let discDepth: Double
    let phase: Double
    let phase2: Double
    let wander: Double

    static func make(count: Int, seed: UInt64) -> [OrbParticle] {
        var generator = SeededGenerator(seed: seed)
        return (0..<count).map { _ in
            let vertical = Double.random(
                in: -1...1,
                using: &generator
            )
            let angle = Double.random(
                in: 0...(Double.pi * 2),
                using: &generator
            )
            let radius = 0.12 + 0.82 * pow(
                Double.random(in: 0...1, using: &generator),
                1.0 / 3.0
            )
            let equator = sqrt(max(0, 1 - vertical * vertical))
            return OrbParticle(
                sphere: Vector3(
                    x: radius * equator * cos(angle),
                    y: radius * vertical,
                    z: radius * equator * sin(angle)
                ),
                ringAngle: Double.random(
                    in: 0...(Double.pi * 2),
                    using: &generator
                ),
                ringTube: Double.random(
                    in: 0...(Double.pi * 2),
                    using: &generator
                ),
                ringRadius: Double.random(
                    in: 0.64...0.90,
                    using: &generator
                ),
                discAngle: Double.random(
                    in: 0...(Double.pi * 2),
                    using: &generator
                ),
                discRadius: sqrt(
                    Double.random(in: 0...1, using: &generator)
                ) * 0.88,
                discDepth: Double.random(
                    in: -1...1,
                    using: &generator
                ),
                phase: Double.random(
                    in: 0...(Double.pi * 2),
                    using: &generator
                ),
                phase2: Double.random(
                    in: 0...(Double.pi * 2),
                    using: &generator
                ),
                wander: Double.random(
                    in: 0.45...1.35,
                    using: &generator
                )
            )
        }
    }
}

private struct Vector3 {
    var x: Double
    var y: Double
    var z: Double

    static func * (value: Vector3, scale: Double) -> Vector3 {
        Vector3(
            x: value.x * scale,
            y: value.y * scale,
            z: value.z * scale
        )
    }

    static func + (lhs: Vector3, rhs: Vector3) -> Vector3 {
        Vector3(
            x: lhs.x + rhs.x,
            y: lhs.y + rhs.y,
            z: lhs.z + rhs.z
        )
    }

    func rotatedY(_ angle: Double) -> Vector3 {
        let cosine = cos(angle)
        let sine = sin(angle)
        return Vector3(
            x: x * cosine - z * sine,
            y: y,
            z: x * sine + z * cosine
        )
    }
}

private struct SeededGenerator: RandomNumberGenerator {
    private var state: UInt64

    init(seed: UInt64) {
        state = seed
    }

    mutating func next() -> UInt64 {
        state = state &* 6_364_136_223_846_793_005 &+ 1
        return state
    }
}
