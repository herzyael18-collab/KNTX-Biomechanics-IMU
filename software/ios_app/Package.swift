// swift-tools-version: 6.0

import PackageDescription

let package = Package(
    name: "KNTX",
    platforms: [
        .iOS(.v17),
        .macOS(.v14),
    ],
    products: [
        // App principal
        .library(
            name: "KNTX",
            targets: ["KNTX"]
        ),
        // Extensión: Actividad en vivo (pantalla bloqueada y Dynamic Island)
        .library(
            name: "KNTXWidget",
            targets: ["KNTXWidget"]
        ),
    ],
    targets: [
        .target(
            name: "KNTX",
            resources: [.copy("Fonts")]
        ),
        .target(
            name: "KNTXWidget"
        ),
    ]
)
