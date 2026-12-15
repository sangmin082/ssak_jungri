import Foundation

/// 코인 가격과 보상. 한곳에 모아 두고 조정한다.
public enum Economy {
    public static let startCoins = 300
    public static let clearReward = 30
    public static let hardMultiplier = 2
    public static let comboBonusFrom = 5   // 콤보 5부터
    public static let comboBonus = 2       // 물건 하나당 코인

    public static let traySlotPrice = 150  // 판 안에서 보관 칸 +1
    public static let thirdBoxPrice = 250  // 판 안에서 상자 +1
    public static let continueSlotPrice = 200 // 실패 뒤 칸 +1로 이어하기
    public static let hintPrice = 80
    public static let refillHeartsPrice = 300

    public static let freeHeartLevels = 20 // 이 레벨까지는 하트가 줄지 않는다
    public static let collectionReward = 50 // 도감 한 종류를 다 모으면

    /// 별: 이어하기·도구 안 쓰면 3, 하나 썼으면 2, 그 이상은 1
    public static func stars(continues: Int, boosters: Int) -> Int {
        let used = continues + boosters
        return used == 0 ? 3 : (used == 1 ? 2 : 1)
    }

    public static func reward(level: Level, stars: Int, combos: Int) -> Int {
        let base = clearReward + (stars - 1) * 10
        return (level.spec.isHard ? base * hardMultiplier : base) + combos
    }
}

/// 하트: 최대 5개, 20분마다 1개. 실패하고 포기할 때만 준다.
public struct Hearts: Codable, Equatable, Sendable {
    public static let max = 5
    public static let refill: TimeInterval = 20 * 60

    public private(set) var count: Int
    /// 마지막으로 하트가 찬 시각 (count < max 일 때만 의미)
    public private(set) var since: Date
    public private(set) var unlimitedUntil: Date?

    public init(now: Date = Date()) {
        count = Hearts.max
        since = now
        unlimitedUntil = nil
    }

    public func isUnlimited(at now: Date) -> Bool { (unlimitedUntil ?? .distantPast) > now }

    /// 시간이 흐른 만큼 채운다
    public mutating func update(now: Date) {
        guard count < Hearts.max else { since = now; return }
        let gained = Int(now.timeIntervalSince(since) / Hearts.refill)
        if gained > 0 {
            count = min(Hearts.max, count + gained)
            since = count >= Hearts.max ? now : since.addingTimeInterval(Double(gained) * Hearts.refill)
        }
    }

    public func available(now: Date) -> Int {
        var copy = self
        copy.update(now: now)
        return copy.isUnlimited(at: now) ? Hearts.max : copy.count
    }

    /// 다음 하트까지 남은 시간 (가득이면 nil)
    public func timeToNext(now: Date) -> TimeInterval? {
        var copy = self
        copy.update(now: now)
        guard copy.count < Hearts.max, !copy.isUnlimited(at: now) else { return nil }
        return Hearts.refill - now.timeIntervalSince(copy.since)
    }

    public func canPlay(now: Date) -> Bool { available(now: now) > 0 }

    public mutating func lose(now: Date) {
        update(now: now)
        guard !isUnlimited(at: now), count > 0 else { return }
        if count == Hearts.max { since = now }
        count -= 1
    }

    public mutating func add(_ n: Int, now: Date) {
        update(now: now)
        count = min(Hearts.max, count + n)
        if count == Hearts.max { since = now }
    }

    public mutating func grantUnlimited(minutes: Int, now: Date) {
        let start = Swift.max(now, unlimitedUntil ?? now)
        unlimitedUntil = start.addingTimeInterval(Double(minutes) * 60)
    }
}

/// 연승: 실패 없이 연속으로 깬 수. 시작할 때 무료 도구를 준다
public enum Streak {
    /// 시작 보너스: 0 없음, 1 돋보기 1개, 2 + 보관 칸 +1, 3 + 상자 +1
    public static func tier(_ wins: Int) -> Int {
        switch wins {
        case ..<3: return 0
        case 3..<5: return 1
        case 5..<10: return 2
        default: return 3
        }
    }
}
