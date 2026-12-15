import Foundation

/// 오늘의 정리와 출석 보상
public enum Daily {
    /// 그 기기 시간대 기준 날짜 번호 (1970-01-01 = 0)
    public static func day(_ date: Date, secondsFromGMT: Int) -> Int {
        Int(((date.timeIntervalSince1970 + Double(secondsFromGMT)) / 86_400).rounded(.down))
    }

    /// 오늘의 정리: 날짜로 정해지는 보통 난이도 판 (모두에게 같다). 하트를 쓰지 않는다.
    public static func level(day: Int, room: Room) -> Level {
        // 요일에 따라 조금씩 다른 크기 (진행도와 상관없이 레벨 14~26 수준)
        let like = 14 + (day % 4) * 4
        var spec = LevelSpec.forLevel(like)
        spec.isHard = false
        spec.parcels = day % 3 == 0 ? 1 : 0
        spec.dust = day % 2 == 0 ? 0.08 : 0
        var level = Generator.level(like, room: room, spec: spec, seed: UInt64(truncatingIfNeeded: day) &* 0xD1B5_4A32_D192_ED03 ^ 0xDA11)
        level.daily = day
        return level
    }

    public static let reward = 100
    /// 7일마다 받는 큰 보상
    public static let weeklyBonus = 300

    /// 출석 보상 7일 주기
    public enum Gift: Equatable, Sendable {
        case coins(Int)
        case stars(Int)
        case unlimitedHearts(minutes: Int)
        case bundle(stars: Int, coins: Int)
    }

    public static let attendance: [Gift] = [
        .coins(50),
        .unlimitedHearts(minutes: 30),
        .coins(100),
        .stars(1),
        .coins(150),
        .unlimitedHearts(minutes: 60),
        .bundle(stars: 2, coins: 300),
    ]
}
