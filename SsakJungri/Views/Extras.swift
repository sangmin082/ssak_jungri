import SwiftUI
import UserNotifications

/// 빨간 점 알림
struct Badge: View {
    var body: some View {
        Text("!").font(Theme.font(16)).foregroundStyle(.white)
            .frame(width: 24, height: 24)
            .background(Circle().fill(Theme.heart))
            .overlay(Circle().stroke(Theme.ink, lineWidth: 2.5))
            .offset(x: 8, y: -8)
    }
}

// MARK: - 출석 보상

struct AttendanceCard: View {
    @EnvironmentObject private var profile: Profile
    @State private var claimed = false
    let close: () -> Void

    var body: some View {
        VStack(spacing: 14) {
            Ribbon(text: "출석 선물", color: Theme.pink).padding(.top, -26)
            Text("매일 들어오면 선물이 커져요! 하루라도 빠지면 처음부터예요.")
                .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.7))
                .multilineTextAlignment(.center)
            let next = claimed ? (profile.attendanceIndex + Daily.attendance.count - 1) % Daily.attendance.count : profile.nextAttendanceIndex
            LazyVGrid(columns: Array(repeating: GridItem(.flexible(), spacing: 8), count: 4), spacing: 8) {
                ForEach(0..<Daily.attendance.count, id: \.self) { i in
                    cell(i, gift: Daily.attendance[i], today: i == next, done: i < next || (claimed && i == next))
                }
            }
            if claimed {
                Button(action: close) { Text("고마워요!").frame(maxWidth: .infinity) }.buttonStyle(.chunky())
            } else {
                Button {
                    if profile.claimAttendance() != nil {
                        claimed = true
                        Sound.play("coin")
                        Haptics.success()
                    }
                } label: { Text("받기").frame(maxWidth: .infinity) }
                .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep))
                .accessibilityIdentifier("claimAttendance")
            }
        }
        .padding(20)
        .padding(.top, 10)
        .card()
        .padding(22)
    }

    private func cell(_ i: Int, gift: Daily.Gift, today: Bool, done: Bool) -> some View {
        VStack(spacing: 4) {
            Text("\(i + 1)일").font(Theme.font(12)).foregroundStyle(Theme.ink)
            giftIcon(gift).frame(height: 30)
            Text(giftText(gift)).font(Theme.font(11, .bold)).foregroundStyle(Theme.ink).lineLimit(1).minimumScaleFactor(0.6)
        }
        .padding(.vertical, 8).padding(.horizontal, 4)
        .frame(maxWidth: .infinity)
        .background(RoundedRectangle(cornerRadius: 12).fill(today ? Theme.butter.opacity(0.6) : .white))
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(today ? Theme.butterDeep : Theme.ink.opacity(0.5), lineWidth: today ? 3.5 : 2))
        .overlay {
            if done {
                Image(systemName: "checkmark.circle.fill").font(.system(size: 26, weight: .bold)).foregroundStyle(Theme.mintDeep)
                    .background(Circle().fill(.white))
            }
        }
    }

    @ViewBuilder private func giftIcon(_ gift: Daily.Gift) -> some View {
        switch gift {
        case .coins: CoinIcon(size: 26)
        case .stars: StarIcon(size: 26)
        case .unlimitedHearts: HeartIcon(size: 26)
        case .bundle: HStack(spacing: 2) { StarIcon(size: 24); CoinIcon(size: 24) }
        }
    }

    private func giftText(_ gift: Daily.Gift) -> String {
        switch gift {
        case .coins(let n): return "\(n)"
        case .stars(let n): return "별 \(n)"
        case .unlimitedHearts(let m): return "∞ \(m)분"
        case .bundle(let s, let c): return "별 \(s) + \(c)"
        }
    }
}

// MARK: - 도감

struct CollectionSheet: View {
    @EnvironmentObject private var profile: Profile

    var body: some View {
        SheetFrame(title: "물건 도감", color: Theme.sky) {
            let total = Catalog.all.reduce(0) { $0 + $1.variants }
            let have = Catalog.all.reduce(0) { $0 + profile.collectedCount($1) }
            Text("모은 물건 \(have) / \(total)").font(Theme.font(18)).foregroundStyle(Theme.ink)
            Text("상자에 담은 물건이 등록돼요. 한 종류를 다 모으면 코인 \(Economy.collectionReward)!")
                .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.7))
                .multilineTextAlignment(.center)
            ForEach(Catalog.all, id: \.id) { c in
                row(c)
            }
        }
    }

    private func row(_ c: Category) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack {
                Text(c.name).font(Theme.font(16)).foregroundStyle(Theme.ink)
                Text("\(profile.collectedCount(c))/\(c.variants)").font(Theme.font(13)).foregroundStyle(Theme.ink.opacity(0.6))
                Spacer()
                if profile.canClaimCollection(c) {
                    Button { profile.claimCollection(c); Sound.play("coin") } label: {
                        HStack(spacing: 3) { Text("받기"); CoinIcon(size: 16); Text("\(Economy.collectionReward)") }.font(Theme.font(14))
                    }
                    .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep, radius: 12))
                } else if profile.data.collectionClaimed.contains(c.id) {
                    Image(systemName: "checkmark.seal.fill").foregroundStyle(Theme.mintDeep).font(.system(size: 20))
                }
            }
            HStack(spacing: 6) {
                ForEach(1...c.variants, id: \.self) { v in
                    let art = c.art(v)
                    let got = profile.isCollected(art)
                    Image(art).resizable().interpolation(.high)
                        .aspectRatio(1, contentMode: .fit)
                        .colorMultiply(got ? .white : Theme.ink)
                        .opacity(got ? 1 : 0.18)
                        .padding(3)
                        .background(RoundedRectangle(cornerRadius: 10).fill(Theme.paper))
                        .overlay {
                            if !got { Text("?").font(Theme.font(18)).foregroundStyle(Theme.ink.opacity(0.35)) }
                        }
                }
            }
        }
        .padding(12)
        .background(RoundedRectangle(cornerRadius: 16).fill(.white))
        .overlay(RoundedRectangle(cornerRadius: 16).stroke(Theme.ink, lineWidth: 2))
    }
}

// MARK: - 알림 (기기 안에서만 예약, 서버 없음)

@MainActor
enum Notifier {
    static func requestPermission() {
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound, .badge]) { _, _ in }
    }

    /// 앱이 뒤로 갈 때 부른다: 하트가 다 찼을 때 / 오늘의 정리 / 3일 쉬었을 때 — 하루 최대 몇 개
    static func schedule() {
        let center = UNUserNotificationCenter.current()
        center.removeAllPendingNotificationRequests()
        let profile = Profile.shared
        guard profile.notificationsAsked else { return }

        if let wait = fullHeartsWait(profile), wait > 60 {
            add("hearts", "하트가 가득 찼어요 ❤️", "\(profile.room.name)을(를) 마저 정리하러 갈까요?", after: wait)
        }
        // 저녁 7시 반: 오늘의 정리 (오늘 했으면 내일)
        var cal = Calendar.current
        cal.timeZone = .current
        let now = Date()
        var at = cal.date(bySettingHour: 19, minute: 30, second: 0, of: now) ?? now
        if profile.dailyDone || at <= now { at = cal.date(byAdding: .day, value: 1, to: at) ?? at }
        add("daily", "오늘의 정리가 도착했어요 🧹", "하트 걱정 없이 한 판! 연속 기록을 이어 가요.", after: at.timeIntervalSince(now))
        // 3일 뒤 점심
        if let later = cal.date(byAdding: .day, value: 3, to: cal.date(bySettingHour: 12, minute: 20, second: 0, of: now) ?? now) {
            add("comeback", "\(profile.room.owner)의 방이 아직 어질러져 있어요", "잠깐만 같이 치워 줄래요? 반짝반짝 ✨", after: later.timeIntervalSince(now))
        }
    }

    private static func fullHeartsWait(_ profile: Profile) -> TimeInterval? {
        guard profile.level > Economy.freeHeartLevels, !profile.heartsUnlimited else { return nil }
        let missing = Hearts.max - profile.heartsAvailable
        guard missing > 0, let next = profile.timeToNextHeart else { return nil }
        return next + Double(missing - 1) * Hearts.refill
    }

    private static func add(_ id: String, _ title: String, _ body: String, after seconds: TimeInterval) {
        let content = UNMutableNotificationContent()
        content.title = title
        content.body = body
        content.sound = .default
        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: max(60, seconds), repeats: false)
        UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
    }
}
