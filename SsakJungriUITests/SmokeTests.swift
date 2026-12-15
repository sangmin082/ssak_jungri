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
