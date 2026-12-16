import XCTest

/// 시뮬레이터에서 앱을 켜고 레벨 1에 들어갔다가 나온다
final class SmokeTests: XCTestCase {
    func testOpenLevelAndQuit() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTest", "-uiTestReset"]
        app.launch()
        let play = app.buttons["play"]
        XCTAssertTrue(play.waitForExistence(timeout: 10))
        play.tap()
        let pause = app.buttons["pause"]
        XCTAssertTrue(pause.waitForExistence(timeout: 10))
        pause.tap()
        app.buttons["quit"].tap()
        XCTAssertTrue(play.waitForExistence(timeout: 10))
    }
}

/// App Store 스크린샷: SHOTS=1 환경에서만 (screenshots.yml)
final class ScreenshotTests: XCTestCase {
    override func setUp() { continueAfterFailure = true }

    private func shot(_ app: XCUIApplication, _ name: String) {
        let a = XCTAttachment(screenshot: app.screenshot())
        a.name = name
        a.lifetime = .keepAlways
        add(a)
    }

    private func launch(room: String, decor: Int, level: Int, count: Int? = nil) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTest", "-shotRoom", room, "-shotDecor", "\(decor)", "-shotLevel", "\(level)"]
        if let count { app.launchArguments += ["-shotDecorCount", "\(count)"] }
        app.launch()
        XCTAssertTrue(app.buttons["play"].waitForExistence(timeout: 15))
        sleep(2)
        return app
    }

    func testStoreShots() throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["SHOTS"] == "1" ||
                          ProcessInfo.processInfo.environment["TEST_RUNNER_SHOTS"] == "1", "스크린샷 실행 아님")
        // 1 집 (거실, 꾸밈 거의 완료)
        var app = launch(room: "living", decor: 2, level: 18)
        shot(app, "1_home")
        // 2 플레이
        app.buttons["play"].tap()
        XCTAssertTrue(app.buttons["pause"].waitForExistence(timeout: 15))
        sleep(3)
        shot(app, "2_play")
        app.terminate()
        // 3 침실 플레이
        app = launch(room: "bedroom", decor: 1, level: 27, count: 3)
        app.buttons["play"].tap()
        XCTAssertTrue(app.buttons["pause"].waitForExistence(timeout: 15))
        sleep(3)
        shot(app, "3_play_bedroom")
        app.terminate()
        // 4 꾸미기 (부엌)
        app = launch(room: "kitchen", decor: 3, level: 40, count: 4)
        shot(app, "4_home_kitchen")
        app.buttons["decor"].tap()
        sleep(2)
        shot(app, "5_decor")
        app.terminate()
        // 6 상점 (인앱 심사 스크린샷 겸용)
        app = launch(room: "bedroom", decor: 3, level: 30)
        shot(app, "6_home_bedroom")
        app.buttons["shop"].tap()
        sleep(2)
        shot(app, "7_shop")
    }
}
