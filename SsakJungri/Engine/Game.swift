import Foundation

/// 주문 상자: category 종류를 need개 담으면 닫힌다
public struct OrderBox: Equatable, Sendable {
    public let category: String
    public let need: Int
    public var have: Int
}

public enum GameEvent: Equatable, Sendable {
    /// 방의 물건이 상자로
    case toBox(item: Int, slot: Int)
    /// 방의 물건이 보관 칸으로
    case toTray(item: Int)
    /// 보관 칸의 물건이 상자로
    case trayToBox(item: Int, slot: Int)
    case boxCompleted(slot: Int, category: String)
    case boxOpened(slot: Int, category: String)
    /// 먼지를 털었다 (물건은 그대로)
    case dustWiped(item: Int)
    /// 택배 상자를 열었다: 안의 물건이 나온다
    case parcelOpened(parcel: Int, items: [Int])
    /// 보관 칸이 꽉 찬 채 맞지 않는 물건을 눌렀다
    case failed(item: Int)
    case won
}

/// 한 판의 상태. 값 타입이라 풀이기가 복사해서 미리 둬 볼 수 있다.
public struct GameState: Sendable {
    public enum Status: Equatable, Sendable { case playing, failed, won }

    public static let boxSlots = 3
    public static let baseTray = 5
    public static let maxTray = 7

    public let level: Level
    /// 아직 방에 있는가 (물건 id = 배열 위치)
    public private(set) var present: [Bool]
    public private(set) var boxes: [OrderBox?]
    public private(set) var thirdBoxUnlocked = false
    public private(set) var tray: [Int] = []
    public private(set) var trayCapacity = GameState.baseTray
    /// 아직 나오지 않은 상자 수
    public private(set) var boxesLeft: [String: Int]
    public private(set) var status: Status = .playing
    /// 아직 먼지에 덮인 물건
    public private(set) var dusty: Set<Int>
    /// 아직 안 연 택배 상자 안의 물건
    public private(set) var hidden: Set<Int>
    /// 별 계산용
    public private(set) var continues = 0
    public private(set) var boostersUsed = 0

    public init(level: Level) {
        self.level = level
        present = Array(repeating: true, count: level.items.count)
        boxes = Array(repeating: nil, count: GameState.boxSlots)
        boxesLeft = level.boxesPerCategory
        trayCapacity = level.spec.trayCapacity
        dusty = Set(level.items.filter(\.dusty).map(\.id))
        hidden = Set(level.items.filter { $0.inside != nil }.map(\.id))
        _ = openBoxes()
    }

    // MARK: - 조회

    public var remainingOnBoard: Int { present.lazy.filter { $0 }.count }
    public var progress: Double {
        let total = Double(level.items.count)
        return total == 0 ? 1 : 1 - Double(remainingOnBoard + tray.count) / total
    }
    public var openSlots: [Int] { thirdBoxUnlocked ? [0, 1, 2] : [0, 1] }
    public var activeCategories: Set<String> { Set(boxes.compactMap { $0?.category }) }

    public func item(_ id: Int) -> PlacedItem { level.items[id] }

    /// 지금 방에 보이는 물건 (택배 상자 안은 빼고)
    public var visible: [Bool] { present.indices.map { present[$0] && !hidden.contains($0) } }

    public func canTap(_ id: Int) -> Bool { present.indices.contains(id) && present[id] && !hidden.contains(id) }

    /// 그 종류를 담을 수 있는 상자 칸
    public func slot(for category: String) -> Int? {
        boxes.firstIndex { $0?.category == category }
    }

    // MARK: - 진행

    public mutating func tap(_ id: Int) -> [GameEvent] {
        guard status == .playing, canTap(id) else { return [] }
        if level.items[id].isParcel {
            present[id] = false
            let contents = level.items.filter { $0.inside == id }.map(\.id)
            hidden.subtract(contents)
            return [.parcelOpened(parcel: id, items: contents)] + checkWin()
        }
        if dusty.contains(id) {
            dusty.remove(id)
            return [.dustWiped(item: id)]
        }
        let category = level.items[id].category
        var events: [GameEvent] = []
        if let slot = slot(for: category) {
            present[id] = false
            events.append(.toBox(item: id, slot: slot))
            events += add(to: slot)
        } else if tray.count < trayCapacity {
            present[id] = false
            tray.append(id)
            events.append(.toTray(item: id))
        } else {
            status = .failed
            return [.failed(item: id)]
        }
        events += checkWin()
        return events
    }

    /// 코인으로 세 번째 상자를 연다
    public mutating func unlockThirdBox() -> [GameEvent] {
        guard !thirdBoxUnlocked, status == .playing else { return [] }
        thirdBoxUnlocked = true
        return openBoxes() + checkWin()
    }

    /// 코인으로 보관 칸을 하나 늘린다 (실패 뒤 이어하기에도 쓴다)
    @discardableResult
    public mutating func addTraySlot() -> Bool {
        guard trayCapacity < GameState.maxTray else { return false }
        trayCapacity += 1
        if status == .failed {
            status = .playing
            continues += 1
        }
        return true
    }

    /// 광고로 이어하기: 보관 칸 앞쪽 물건 count개를 방의 제자리로 돌려놓는다
    public mutating func returnTrayItems(_ count: Int = 3) -> [Int] {
        let back = Array(tray.prefix(count))
        tray.removeFirst(back.count)
        for id in back { present[id] = true }
        if status == .failed {
            status = .playing
            continues += 1
        }
        return back
    }

    /// 도구 "채우기": 그 상자에 맞는 물건을 보관 칸 → 방 순서로 모두 날려 넣는다
    public mutating func fill(slot: Int) -> [GameEvent] {
        guard status == .playing, let box = boxes[slot] else { return [] }
        boostersUsed += 1
        var events: [GameEvent] = []
        var needed = box.need - box.have
        for id in tray where needed > 0 && level.items[id].category == box.category {
            tray.removeAll { $0 == id }
            events.append(.trayToBox(item: id, slot: slot))
            boxes[slot]!.have += 1
            needed -= 1
        }
        for id in present.indices.reversed() where needed > 0 && present[id] && level.items[id].category == box.category {
            present[id] = false
            dusty.remove(id)
            hidden.remove(id)
            events.append(.toBox(item: id, slot: slot))
            boxes[slot]!.have += 1
            needed -= 1
        }
        events += completeIfFull(slot)
        events += checkWin()
        return events
    }

    /// 도구 "돋보기"가 가리킬 물건 (지금 상자에 맞고 잘 보이는 것 중 가장 위)
    public mutating func hint(counting: Bool = true) -> Int? {
        let active = activeCategories
        let candidates = Visibility.accessible(items: level.items, present: visible, threshold: 0.45)
            .filter { active.contains(level.items[$0].category) }
        guard let best = candidates.last ?? present.indices.last(where: { canTap($0) && active.contains(level.items[$0].category) })
        else { return nil }
        if counting { boostersUsed += 1 }
        return best
    }

    // MARK: - 안쪽

    private mutating func add(to slot: Int) -> [GameEvent] {
        boxes[slot]!.have += 1
        return completeIfFull(slot)
    }

    private mutating func completeIfFull(_ slot: Int) -> [GameEvent] {
        guard let box = boxes[slot], box.have >= box.need else { return [] }
        boxes[slot] = nil
        return [.boxCompleted(slot: slot, category: box.category)] + openBoxes()
    }

    /// 빈 상자 칸에 다음 주문을 채우고, 보관 칸에 맞는 물건이 있으면 옮긴다
    private mutating func openBoxes() -> [GameEvent] {
        var events: [GameEvent] = []
        var changed = true
        while changed {
            changed = false
            for slot in openSlots where boxes[slot] == nil {
                guard let category = nextCategory() else { continue }
                boxesLeft[category, default: 0] -= 1
                boxes[slot] = OrderBox(category: category, need: level.spec.boxSize, have: 0)
                events.append(.boxOpened(slot: slot, category: category))
                for id in tray where level.items[id].category == category && boxes[slot] != nil && boxes[slot]!.have < boxes[slot]!.need {
                    tray.removeAll { $0 == id }
                    events.append(.trayToBox(item: id, slot: slot))
                    boxes[slot]!.have += 1
                }
                if let box = boxes[slot], box.have >= box.need {
                    boxes[slot] = nil
                    events.append(.boxCompleted(slot: slot, category: category))
                }
                changed = true
            }
        }
        return events
    }

    /// 다음에 열 상자의 종류: 보관 칸에 많이 쌓인 종류 먼저, 같으면 레벨이 정한 순서
    private func nextCategory() -> String? {
        let active = activeCategories
        let candidates = level.categoryOrder.filter { (boxesLeft[$0] ?? 0) > 0 && !active.contains($0) }
        guard !candidates.isEmpty else { return nil }
        let inTray = Dictionary(grouping: tray, by: { level.items[$0].category }).mapValues(\.count)
        return candidates.enumerated().max { a, b in
            let ca = inTray[a.element] ?? 0, cb = inTray[b.element] ?? 0
            return ca != cb ? ca < cb : a.offset > b.offset
        }?.element
    }

    private mutating func checkWin() -> [GameEvent] {
        guard status == .playing, tray.isEmpty, !present.contains(true) else { return [] }
        status = .won
        return [.won]
    }
}
