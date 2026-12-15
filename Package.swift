// swift-tools-version:5.9
// 게임 엔진만 묶은 패키지 — Mac 없이(리눅스/CI) `swift test`로 규칙과 레벨 생성기를 검증한다.
// 앱 타깃은 SsakJungri.xcodeproj가 같은 소스를 직접 컴파일한다.
import PackageDescription

let package = Package(
    name: "SsakJungriCore",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "SsakJungriCore", targets: ["SsakJungriCore"]),
    ],
    targets: [
        .target(
            name: "SsakJungriCore",
            path: "SsakJungri",
            exclude: ["App", "Views", "Ads", "Store", "Audio", "Assets.xcassets", "Info.plist", "PrivacyInfo.xcprivacy"],
            sources: ["Engine"]
        ),
        .testTarget(
            name: "SsakJungriCoreTests",
            dependencies: ["SsakJungriCore"],
            path: "Tests/SsakJungriCoreTests"
        ),
    ]
)
