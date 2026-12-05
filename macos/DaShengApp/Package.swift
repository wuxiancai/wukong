// swift-tools-version: 6.1

import PackageDescription

let package = Package(
    name: "DaSheng",
    platforms: [
        .macOS(.v14),
    ],
    products: [
        .executable(name: "DaShengApp", targets: ["DaShengApp"]),
    ],
    targets: [
        .executableTarget(
            name: "DaShengApp",
            path: "Sources/DaShengApp"
        ),
        .testTarget(
            name: "DaShengAppTests",
            dependencies: ["DaShengApp"],
            path: "Tests/DaShengAppTests"
        ),
    ],
    swiftLanguageModes: [.v5]
)
