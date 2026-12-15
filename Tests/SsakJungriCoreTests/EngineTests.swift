import XCTest
@testable import SsakJungriCore

final class EngineTests: XCTestCase {
    func testSameLevelIsDeterministic() {
        let a = Generator.level(17), b = Generator.level(17)
        XCTAssertEqual(a.items, b.items)
        XCTAssertEqual(a.categoryOrder, b.categoryOrder)
    }

    func testFirstLevelIsTutorialSized() {
        let level = Generator.level(1)
        XCTAssertEqual(level.items.count, 6)
        XCTAssertEqual(Set(level.items.map(\.category)), ["fruit", "toy"])
    }

    /// 앞쪽 200레벨이 모두 풀리고, 종류별 개수가 상자 크기의 배수인지
    func testFirstLevelsAreSolvable() {
        for n in 1...200 {
            let level = Generator.level(n)
            XCTAssertNotNil(Solver.solve(level), "레벨 \(n)을 풀 수 없다")
            XCTAssertLessThanOrEqual(level.items.count, Generator.maxItems)
            let counts = Dictionary(grouping: level.items.filter { !$0.isParcel }, by: \.category).mapValues(\.count)
            for (category, count) in counts {
                XCTAssertEqual(count, level.spec.boxSize * level.boxesPerCategory[category]!, "레벨 \(n) \(category)")
            }
            XCTAssertEqual(level.items.map(\.id), Array(level.items.indices))
            for item in level.items {
                XCTAssertTrue(item.x > 0 && item.x < Room.width && item.y > 0 && item.y < Room.height)
            }
        }
    }

    func testEveryRoomIsSolvable() {
        for room in Rooms.all {
            XCTAssertEqual(room.layers.count, room.slots.count, room.id)
            for n in stride(from: 1, through: 120, by: 7) {
                let level = Generator.level(n, room: room)
                XCTAssertNotNil(level.solverTrayPeak, "\(room.id) level \(n)")
            }
        }
    }

    func testDifficultyGrows() {
        XCTAssertLessThan(Generator.level(3).items.count, Generator.level(30).items.count)
        XCTAssertTrue(LevelSpec.forLevel(15).isHard)
        XCTAssertFalse(LevelSpec.forLevel(16).isHard)
    }

    func testTappingMatchingItemFillsBoxAndWins() {
        let level = Generator.level(1)
        var game = GameState(level: level)
        XCTAssertEqual(game.boxes.compactMap { $0 }.count, 2)
        var guardCount = 0
        while game.status == .playing && guardCount < 50 {
            guardCount += 1
            let active = game.activeCategories
            let id = game.present.indices.last { game.present[$0] && active.contains(level.items[$0].category) }!
            _ = game.tap(id)
        }
        XCTAssertEqual(game.status, .won)
    }

    func testTrayOverflowFailsAndContinueRecovers() {
        let level = Generator.level(30)
        var game = GameState(level: level)
        // 상자에 안 맞는 물건만 골라 누른다
        var failed = false
        for _ in 0..<20 {
            let active = game.activeCategories
            guard let id = game.present.indices.first(where: { game.present[$0] && !active.contains(level.items[$0].category) }) else { break }
            let events = game.tap(id)
            if events.contains(.failed(item: id)) { failed = true; break }
        }
        XCTAssertTrue(failed)
        XCTAssertEqual(game.status, .failed)
        XCTAssertEqual(game.tray.count, game.trayCapacity)
        let back = game.returnTrayItems(3)
        XCTAssertEqual(back.count, 3)
        XCTAssertEqual(game.status, .playing)
        XCTAssertTrue(back.allSatisfy { game.present[$0] })
        XCTAssertEqual(game.continues, 1)
    }

    func testNewBoxPullsMatchingItemsFromTray() {
        let level = Generator.level(30)
        var game = GameState(level: level)
        let active = game.activeCategories
        // 아직 상자가 없는 종류 하나를 보관 칸에 2개 넣는다
        let waiting = level.categoryOrder.first { !active.contains($0) }!
        let ids = level.items.filter { $0.category == waiting && game.canTap($0.id) && !game.dusty.contains($0.id) }.prefix(2).map(\.id)
        XCTAssertEqual(ids.count, 2)
        for id in ids { _ = game.tap(id) }
        XCTAssertEqual(game.tray.count, 2)
        // 세 번째 상자를 열면 그 종류가 우선 나오고 보관 칸에서 옮겨진다
        let events = game.unlockThirdBox()
        XCTAssertTrue(events.contains(.boxOpened(slot: 2, category: waiting)))
        XCTAssertEqual(game.tray.count, 0)
        XCTAssertEqual(game.boxes[2]?.have, 2)
    }

    func testFillBooster() {
        let level = Generator.level(10)
        var game = GameState(level: level)
        let category = game.boxes[0]!.category
        let events = game.fill(slot: 0)
        XCTAssertTrue(events.contains(.boxCompleted(slot: 0, category: category)))
        XCTAssertEqual(game.boostersUsed, 1)
    }

    func testDustNeedsTwoTaps() {
        let level = Generator.level(40)
        let dusty = level.items.filter(\.dusty)
        XCTAssertFalse(dusty.isEmpty)
        var game = GameState(level: level)
        let id = dusty[0].id
        XCTAssertEqual(game.tap(id), [.dustWiped(item: id)])
        XCTAssertTrue(game.present[id])
        XCTAssertFalse(game.tap(id).isEmpty)
        XCTAssertFalse(game.present[id])
    }

    func testParcelHidesItemsUntilOpened() {
        let level = Generator.level(40)
        let parcels = level.items.filter(\.isParcel)
        XCTAssertEqual(parcels.count, 2)
        var game = GameState(level: level)
        let parcel = parcels[0].id
        let inside = level.items.filter { $0.inside == parcel }.map(\.id)
        XCTAssertGreaterThanOrEqual(inside.count, 3)
        XCTAssertTrue(inside.allSatisfy { !game.canTap($0) })
        XCTAssertEqual(game.tap(inside[0]), [])
        let events = game.tap(parcel)
        XCTAssertEqual(events, [.parcelOpened(parcel: parcel, items: inside)])
        XCTAssertTrue(inside.allSatisfy { game.canTap($0) })
        // 상자 자체는 상자 종류가 아니다
        XCTAssertNil(level.boxesPerCategory[PlacedItem.parcel])
    }

    func testNoGimmicksEarly() {
        for n in 1...15 {
            let level = Generator.level(n)
            XCTAssertFalse(level.items.contains { $0.dusty || $0.isParcel || $0.inside != nil }, "레벨 \(n)")
        }
    }

    func testHintPointsAtMatchingItem() {
        let level = Generator.level(40)
        var game = GameState(level: level)
        let id = game.hint()!
        XCTAssertTrue(game.activeCategories.contains(level.items[id].category))
    }
}

final class DiagTests: XCTestCase {
    func testPrintCurve() throws {
        try XCTSkipUnless(ProcessInfo.processInfo.environment["DIAG"] != nil)
        for n in [1, 2, 3, 5, 8, 10, 15, 20, 30, 45, 60, 100, 150, 199, 200] {
            let l = Generator.level(n)
            print("L\(n) items=\(l.items.count) cats=\(l.boxesPerCategory.count) box=\(l.spec.boxSize) hard=\(l.spec.isHard) peak=\(l.solverTrayPeak) solved=\(Solver.solve(l) != nil)")
        }
    }
}

final class DailyTests: XCTestCase {
    func testDayIndexUsesLocalMidnight() {
        // 2026-12-15 23:30 UTC = 12-16 08:30 KST
        let date = Date(timeIntervalSince1970: 1_797_377_400)
        XCTAssertEqual(Daily.day(date, secondsFromGMT: 9 * 3600), Daily.day(date, secondsFromGMT: 0) + 1)
    }

    func testDailyIsDeterministicAndSolvable() {
        for day in 20_000..<20_030 {
            let a = Daily.level(day: day, room: Rooms.living)
            XCTAssertEqual(a.items, Daily.level(day: day, room: Rooms.living).items)
            XCTAssertEqual(a.daily, day)
            XCTAssertNotNil(Solver.solve(a), "날짜 \(day)")
        }
        XCTAssertNotEqual(Daily.level(day: 20_000, room: Rooms.living).items, Daily.level(day: 20_001, room: Rooms.living).items)
    }
}

final class HeartsTests: XCTestCase {
    func testLoseAndRefill() {
        let t0 = Date(timeIntervalSince1970: 1_000_000)
        var h = Hearts(now: t0)
        h.lose(now: t0)
        h.lose(now: t0)
        XCTAssertEqual(h.available(now: t0), 3)
        XCTAssertEqual(h.available(now: t0.addingTimeInterval(Hearts.refill + 1)), 4)
        XCTAssertEqual(h.available(now: t0.addingTimeInterval(Hearts.refill * 10)), 5)
        XCTAssertEqual(h.timeToNext(now: t0.addingTimeInterval(60))!, Hearts.refill - 60, accuracy: 0.5)
    }

    func testUnlimited() {
        let t0 = Date(timeIntervalSince1970: 1_000_000)
        var h = Hearts(now: t0)
        for _ in 0..<5 { h.lose(now: t0) }
        XCTAssertFalse(h.canPlay(now: t0))
        h.grantUnlimited(minutes: 30, now: t0)
        XCTAssertTrue(h.canPlay(now: t0.addingTimeInterval(60)))
        h.lose(now: t0.addingTimeInterval(60))
        XCTAssertEqual(h.count, 0)
        XCTAssertEqual(h.available(now: t0.addingTimeInterval(31 * 60)), 1) // 무제한이 끝난 뒤엔 20분마다 하나씩
    }

    func testStars() {
        XCTAssertEqual(Economy.stars(continues: 0, boosters: 0), 3)
        XCTAssertEqual(Economy.stars(continues: 1, boosters: 0), 2)
        XCTAssertEqual(Economy.stars(continues: 1, boosters: 2), 1)
    }
}

final class ExportTests: XCTestCase {
    /// EXPORT=경로 이면 레벨 배치를 JSON으로 쓴다 (미리보기 그림용)
    func testExportLevels() throws {
        guard let path = ProcessInfo.processInfo.environment["EXPORT"] else { throw XCTSkip("EXPORT 없음") }
        var out: [[String: Any]] = []
        for n in [1, 5, 15, 30, 60] {
            let l = Generator.level(n)
            out.append(["n": n, "items": l.items.map { ["art": $0.art, "x": $0.x, "y": $0.y, "size": $0.size, "rot": $0.rotation] }])
        }
        try JSONSerialization.data(withJSONObject: out).write(to: URL(fileURLWithPath: path))
    }
}
