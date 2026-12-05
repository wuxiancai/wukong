import Combine
import Foundation

enum AppLanguage: String, CaseIterable, Identifiable {
    case simplifiedChinese = "zh-Hans"
    case english = "en"

    var id: String { rawValue }

    var title: String {
        switch self {
        case .simplifiedChinese:
            return "简体中文"
        case .english:
            return "English"
        }
    }
}

enum AppTextSize: String, CaseIterable, Identifiable {
    case small
    case standard
    case large

    var id: String { rawValue }

    func title(language: AppLanguage) -> String {
        if language == .english {
            switch self {
            case .small:
                return "Small"
            case .standard:
                return "Standard"
            case .large:
                return "Large"
            }
        }
        switch self {
        case .small:
            return "小"
        case .standard:
            return "标准"
        case .large:
            return "大"
        }
    }
}

@MainActor
final class AppLanguageStore: ObservableObject {
    static let shared = AppLanguageStore()

    @Published var language: AppLanguage {
        didSet {
            defaults.set(language.rawValue, forKey: Self.defaultsKey)
        }
    }
    @Published var textSize: AppTextSize {
        didSet {
            defaults.set(textSize.rawValue, forKey: Self.textSizeKey)
        }
    }

    private static let defaultsKey = "app.language"
    private static let textSizeKey = "app.text-size"
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        if let raw = defaults.string(forKey: Self.defaultsKey),
           let saved = AppLanguage(rawValue: raw) {
            language = saved
        } else if Locale.preferredLanguages.first?.hasPrefix("zh") == true {
            language = .simplifiedChinese
        } else {
            language = .english
        }
        if let raw = defaults.string(forKey: Self.textSizeKey),
           let saved = AppTextSize(rawValue: raw) {
            textSize = saved
        } else {
            textSize = .standard
        }
    }

    func text(_ chinese: String, _ english: String) -> String {
        language == .english ? english : chinese
    }
}
