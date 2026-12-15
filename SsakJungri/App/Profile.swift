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
        timer = Timer.scheduledTimer(withTimeInterval: 1, repeats: true) { _ in
            Task { @MainActor in Profile.shared.now = Date() }
        }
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
