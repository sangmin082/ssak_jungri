import Foundation
import SwiftUI

/// 저장되는 플레이어 상태
struct ProfileData: Codable {
    var level = 1
    var stars = 0
    var coins = Economy.startCoins
    var hearts = Hearts()
    /// 방 id → 슬롯 id → 스타일 (없으면 0 = 낡은 상태)
    var decor: [String: [String: Int]] = [:]
    var roomIndex = 0
    var winStreak = 0
    var bestStreak = 0
    var soundOn = true
    var hapticsOn = true
    /// 광고 빈도 관리
    var winsSinceInterstitial = 0
    var interstitialsShown = 0
    var removeAdsOffered = false
    /// 오늘의 정리
    var lastDailyDay: Int?
    var dailyStreak = 0
    /// 출석: 마지막으로 받은 날, 다음에 받을 칸 (0...6)
    var attendanceDay: Int?
    var attendanceIndex = 0
    /// 도감: 상자에 담아 본 물건 그림, 보상을 받은 종류
    var collected: Set<String> = []
    var collectionClaimed: Set<String> = []
    var notificationsAsked = false

    init() {}

    // 예전 저장본에 없는 칸은 기본값으로 읽는다
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let d = ProfileData()
        level = try c.decodeIfPresent(Int.self, forKey: .level) ?? d.level
        stars = try c.decodeIfPresent(Int.self, forKey: .stars) ?? d.stars
        coins = try c.decodeIfPresent(Int.self, forKey: .coins) ?? d.coins
        hearts = try c.decodeIfPresent(Hearts.self, forKey: .hearts) ?? d.hearts
        decor = try c.decodeIfPresent([String: [String: Int]].self, forKey: .decor) ?? d.decor
        roomIndex = try c.decodeIfPresent(Int.self, forKey: .roomIndex) ?? d.roomIndex
        winStreak = try c.decodeIfPresent(Int.self, forKey: .winStreak) ?? d.winStreak
        bestStreak = try c.decodeIfPresent(Int.self, forKey: .bestStreak) ?? d.bestStreak
        soundOn = try c.decodeIfPresent(Bool.self, forKey: .soundOn) ?? d.soundOn
        hapticsOn = try c.decodeIfPresent(Bool.self, forKey: .hapticsOn) ?? d.hapticsOn
        winsSinceInterstitial = try c.decodeIfPresent(Int.self, forKey: .winsSinceInterstitial) ?? d.winsSinceInterstitial
        interstitialsShown = try c.decodeIfPresent(Int.self, forKey: .interstitialsShown) ?? d.interstitialsShown
        removeAdsOffered = try c.decodeIfPresent(Bool.self, forKey: .removeAdsOffered) ?? d.removeAdsOffered
        lastDailyDay = try c.decodeIfPresent(Int.self, forKey: .lastDailyDay)
        dailyStreak = try c.decodeIfPresent(Int.self, forKey: .dailyStreak) ?? d.dailyStreak
        attendanceDay = try c.decodeIfPresent(Int.self, forKey: .attendanceDay)
        attendanceIndex = try c.decodeIfPresent(Int.self, forKey: .attendanceIndex) ?? d.attendanceIndex
        collected = try c.decodeIfPresent(Set<String>.self, forKey: .collected) ?? d.collected
        collectionClaimed = try c.decodeIfPresent(Set<String>.self, forKey: .collectionClaimed) ?? d.collectionClaimed
        notificationsAsked = try c.decodeIfPresent(Bool.self, forKey: .notificationsAsked) ?? d.notificationsAsked
    }
}

@MainActor
final class Profile: ObservableObject {
    static let shared = Profile()
    private static let key = "profile.v1"

    @Published private(set) var data: ProfileData {
        didSet { save() }
    }
    /// 하트 타이머 화면 갱신용
    @Published var now = Date()
    private var timer: Timer?

    private init() {
        if let raw = UserDefaults.standard.data(forKey: Profile.key),
           let decoded = try? JSONDecoder().decode(ProfileData.self, from: raw) {
            data = decoded
        } else {
            data = ProfileData()
        }
        // UI 테스트: 처음 상태로
        if ProcessInfo.processInfo.arguments.contains("-uiTestReset") { data = ProfileData() }
        applyScreenshotState()
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in
            Task { @MainActor in Profile.shared.now = Date() }
        }
    }

    /// 스토어 스크린샷용 상태 (UI 테스트에서만): -shotRoom 방id -shotDecor 0~3 -shotLevel n
    private func applyScreenshotState() {
        let args = ProcessInfo.processInfo.arguments
        guard args.contains("-uiTest"), let i = args.firstIndex(of: "-shotRoom"), i + 1 < args.count else { return }
        func value(_ key: String) -> Int? {
            guard let k = args.firstIndex(of: key), k + 1 < args.count else { return nil }
            return Int(args[k + 1])
        }
        var d = ProfileData()
        let roomID = args[i + 1]
        d.roomIndex = Rooms.all.firstIndex { $0.id == roomID } ?? 0
        let room = Rooms.all[d.roomIndex]
        let style = value("-shotDecor") ?? 0
        if style > 0 {
            // 스타일을 칸마다 조금씩 섞어 자연스럽게
            var styles: [String: Int] = [:]
            for (k, slot) in room.slots.enumerated() { styles[slot.id] = (style - 1 + (k % 3 == 2 ? 1 : 0)) % 3 + 1 }
            if let only = value("-shotDecorCount") {
                for slot in room.slots.dropFirst(only) { styles[slot.id] = nil }
            }
            d.decor[room.id] = styles
        }
        d.level = value("-shotLevel") ?? 12
        d.coins = 2450
        d.stars = 6
        d.winStreak = 5
        d.bestStreak = 9
        d.notificationsAsked = true
        let now = Date()
        d.attendanceDay = Daily.day(now, secondsFromGMT: TimeZone.current.secondsFromGMT(for: now))
        data = d
    }

    private func save() {
        if let raw = try? JSONEncoder().encode(data) { UserDefaults.standard.set(raw, forKey: Profile.key) }
    }

    // MARK: - 조회

    var level: Int { data.level }
    var stars: Int { data.stars }
    var coins: Int { data.coins }
    var room: Room { Rooms.all[min(data.roomIndex, Rooms.all.count - 1)] }
    var soundOn: Bool { data.soundOn }
    var hapticsOn: Bool { data.hapticsOn }
    var winStreak: Int { data.winStreak }

    var heartsAvailable: Int { data.hearts.available(now: now) }
    var heartsUnlimited: Bool { data.hearts.isUnlimited(at: now) }
    var canPlay: Bool { !heartsMatter(level: level) || data.hearts.canPlay(now: now) }
    var timeToNextHeart: TimeInterval? { data.hearts.timeToNext(now: now) }
    var unlimitedLeft: TimeInterval? {
        guard let until = data.hearts.unlimitedUntil, until > now else { return nil }
        return until.timeIntervalSince(now)
    }

    func heartsMatter(level: Int) -> Bool { level > Economy.freeHeartLevels }

    func style(_ slot: String, room: Room? = nil) -> Int {
        data.decor[(room ?? self.room).id]?[slot] ?? 0
    }

    var decorDone: Int { room.slots.filter { style($0.id) > 0 }.count }
    var roomComplete: Bool { decorDone == room.slots.count }
    /// 지금 별로 할 수 있는 꾸미기가 있는가
    var canDecorate: Bool { room.slots.contains { style($0.id) == 0 && $0.cost <= stars } }

    // MARK: - 바꾸기

    func addCoins(_ n: Int) { data.coins += n }

    func spend(_ n: Int) -> Bool {
        guard data.coins >= n else { return false }
        data.coins -= n
        return true
    }

    func winLevel(stars: Int, coins: Int) {
        data.level += 1
        data.stars += stars
        data.coins += coins
        data.winStreak += 1
        data.bestStreak = max(data.bestStreak, data.winStreak)
        data.winsSinceInterstitial += 1
    }

    /// 실패하고 포기 (레벨 20 이후는 하트 하나)
    func loseLevel(_ level: Int) {
        data.winStreak = 0
        if heartsMatter(level: level) { data.hearts.lose(now: Date()) }
    }

    func addHearts(_ n: Int) { data.hearts.add(n, now: Date()) }
    func refillHearts() { data.hearts.add(Hearts.max, now: Date()) }
    func grantUnlimitedHearts(minutes: Int) { data.hearts.grantUnlimited(minutes: minutes, now: Date()) }

    /// 꾸미기: 처음이면 별을 쓰고, 이미 한 곳은 스타일만 무료로 바꾼다
    @discardableResult
    func decorate(_ slot: DecorSlot, style: Int) -> Bool {
        let first = self.style(slot.id) == 0
        if first {
            guard data.stars >= slot.cost else { return false }
            data.stars -= slot.cost
        }
        data.decor[room.id, default: [:]][slot.id] = style
        return true
    }

    // MARK: - 오늘의 정리 · 출석

    var today: Int { Daily.day(now, secondsFromGMT: TimeZone.current.secondsFromGMT(for: now)) }
    var dailyDone: Bool { data.lastDailyDay == today }
    var dailyStreak: Int {
        guard let last = data.lastDailyDay, last >= today - 1 else { return 0 }
        return data.dailyStreak
    }

    /// 오늘의 정리를 깼다: 코인(7일째마다 큰 보상)과 별 1개
    func winDaily(day: Int) -> (coins: Int, weekly: Bool) {
        let streak = (data.lastDailyDay == day - 1) ? data.dailyStreak + 1 : 1
        data.lastDailyDay = day
        data.dailyStreak = streak
        let weekly = streak % 7 == 0
        let coins = Daily.reward + (weekly ? Daily.weeklyBonus : 0)
        data.coins += coins
        data.stars += 1
        data.winsSinceInterstitial += 1
        return (coins, weekly)
    }

    var attendanceAvailable: Bool { data.attendanceDay != today }
    var attendanceIndex: Int { data.attendanceIndex % Daily.attendance.count }

    func claimAttendance() -> Daily.Gift? {
        guard attendanceAvailable else { return nil }
        // 하루 이상 빠지면 처음 칸부터
        if let last = data.attendanceDay, last < today - 1 { data.attendanceIndex = 0 }
        let gift = Daily.attendance[data.attendanceIndex % Daily.attendance.count]
        data.attendanceDay = today
        data.attendanceIndex = (data.attendanceIndex % Daily.attendance.count) + 1
        switch gift {
        case .coins(let n): data.coins += n
        case .stars(let n): data.stars += n
        case .unlimitedHearts(let m): data.hearts.grantUnlimited(minutes: m, now: Date())
        case .bundle(let st, let c): data.stars += st; data.coins += c
        }
        return gift
    }

    /// 다음에 받을 출석 칸 (빠진 날이 있으면 처음부터)
    var nextAttendanceIndex: Int {
        if let last = data.attendanceDay, last < today - 1 { return 0 }
        return data.attendanceIndex % Daily.attendance.count
    }

    // MARK: - 도감

    /// 처음 담은 물건이면 true
    @discardableResult
    func collect(_ art: String) -> Bool {
        guard !data.collected.contains(art) else { return false }
        data.collected.insert(art)
        return true
    }

    func isCollected(_ art: String) -> Bool { data.collected.contains(art) }

    func collectedCount(_ c: Category) -> Int { (1...c.variants).filter { isCollected(c.art($0)) }.count }

    func canClaimCollection(_ c: Category) -> Bool {
        collectedCount(c) == c.variants && !data.collectionClaimed.contains(c.id)
    }

    var collectionClaimable: Bool { Catalog.all.contains { canClaimCollection($0) } }

    func claimCollection(_ c: Category) {
        guard canClaimCollection(c) else { return }
        data.collectionClaimed.insert(c.id)
        data.coins += Economy.collectionReward
    }

    // MARK: - 방 넘어가기

    var hasNextRoom: Bool { data.roomIndex + 1 < Rooms.all.count }

    func advanceRoom() {
        guard roomComplete, hasNextRoom else { return }
        data.roomIndex += 1
    }

    var notificationsAsked: Bool { data.notificationsAsked }
    func markNotificationsAsked() { data.notificationsAsked = true }

    func setSound(_ on: Bool) { data.soundOn = on }
    func setHaptics(_ on: Bool) { data.hapticsOn = on }

    /// 전면 광고를 보여 줄 차례인가: 6레벨부터, 3판마다, 앞 광고와 90초 이상
    func interstitialDue(lastShown: Date?) -> Bool {
        guard data.level > 6, data.winsSinceInterstitial >= 3 else { return false }
        if let lastShown, Date().timeIntervalSince(lastShown) < 90 { return false }
        return true
    }

    func didShowInterstitial() {
        data.winsSinceInterstitial = 0
        data.interstitialsShown += 1
    }

    /// 전면 광고를 3번 본 뒤 한 번만 광고 제거를 권한다
    func shouldOfferRemoveAds() -> Bool {
        guard !data.removeAdsOffered, data.interstitialsShown >= 3, !Store.shared.adsRemoved else { return false }
        data.removeAdsOffered = true
        return true
    }
}
