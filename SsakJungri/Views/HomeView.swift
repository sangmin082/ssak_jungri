import SwiftUI

struct PlaySession: Identifiable {
    let id = UUID()
    let level: Level
    let streakTier: Int
}

enum HomeSheet: String, Identifiable {
    case decor, shop, hearts, settings, collection
    var id: String { rawValue }
}

struct HomeView: View {
    @EnvironmentObject private var profile: Profile
    @ObservedObject private var store = Store.shared
    @State private var session: PlaySession?
    @State private var sheet: HomeSheet?
    @State private var celebrate = 0
    @State private var bounceDecor = false
    @State private var bouncePlay = false
    @State private var attendance = false

    var body: some View {
        ZStack {
            Backdrop()
            // 방 그림이 화면을 꽉 채우는 배경
            roomBackground
            VStack(spacing: 0) {
                VStack(spacing: 10) {
                    topBar
                    roomTitle
                    Spacer(minLength: 0)
                    HStack(alignment: .bottom) {
                        VStack(alignment: .leading, spacing: 12) {
                            if store.starterOffered() { starterButton }
                            streakBadge
                        }
                        Spacer()
                        sideButtons
                    }
                    nextRoomButton
                    playRow
                }
                .padding(.horizontal, 14)
                .padding(.top, 6)
                .padding(.bottom, 10)
                // 배너는 화면 폭 그대로 (안쪽 여백에 넣으면 화면보다 넓어져 양옆이 잘린다)
                BannerAd()
            }

            if attendance {
                Dim().onTapGesture { attendance = false }
                AttendanceCard { attendance = false }
                    .environmentObject(profile)
                    .transition(.scale.combined(with: .opacity))
            }
        }
        .fullScreenCover(item: $session) { s in
            PlayView(level: s.level, streakTier: s.streakTier) { won in
                session = nil
                afterLevel(won: won)
            }
            .environmentObject(profile)
        }
        .sheet(item: $sheet) { which in
            switch which {
            case .decor: DecorSheet { celebrateDecor() }.environmentObject(profile)
            case .shop: ShopSheet()
            case .hearts: HeartsSheet { sheet = nil; startLevel() }.environmentObject(profile)
            case .settings: SettingsSheet().environmentObject(profile)
            case .collection: CollectionSheet().environmentObject(profile)
            }
        }
        .onAppear {
            bouncePlay = true
            showAttendanceIfNeeded()
        }
        .onChange(of: profile.today) { _, _ in showAttendanceIfNeeded() }
    }

    // MARK: - 위

    private var topBar: some View {
        HStack(spacing: 8) {
            Button { sheet = .hearts } label: {
                Pill(icon: HeartIcon(size: 20), text: heartsText)
            }
            .accessibilityIdentifier("hearts")
            Button { sheet = .shop } label: {
                Pill(icon: CoinIcon(size: 20), text: "\(profile.coins)")
            }
            .accessibilityIdentifier("shop")
            Spacer()
            if !store.adsRemoved {
                Button { sheet = .shop } label: {
                    UIIcon(name: "noads", size: 26)
                }
                .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep, radius: 14))
            }
            Button { sheet = .settings } label: {
                UIIcon(name: "settings", size: 26)
            }
            .buttonStyle(.chunky(Theme.sky, Theme.skyDeep, radius: 14))
        }
    }

    private var heartsText: String {
        if let left = profile.unlimitedLeft { return "∞ \(clock(left))" }
        let n = profile.heartsAvailable
        if n >= Hearts.max { return "\(n) 가득" }
        if let t = profile.timeToNextHeart { return "\(n)  \(clock(t))" }
        return "\(n)"
    }

    // MARK: - 방

    private var roomBackground: some View {
        GeometryReader { geo in
            let W = geo.size.width, H = geo.size.height
            let sc = max(W / Room.width, H / Room.height)
            ZStack {
                RoomView(room: profile.room, styles: profile.data.decor[profile.room.id] ?? [:])
                if celebrate > 0 { Sparkles().id(celebrate).allowsHitTesting(false) }
            }
            .frame(width: Room.width * sc, height: Room.height * sc)
            .position(x: W / 2, y: H / 2)
        }
        .ignoresSafeArea()
        .allowsHitTesting(false)
    }

    private var roomTitle: some View {
        VStack(spacing: 2) {
            Text(profile.room.name).font(Theme.font(18)).foregroundStyle(Theme.ink)
            Text(profile.roomComplete ? (profile.hasNextRoom ? "방 완성! 다음 방이 기다려요" : "방 완성! 새 방은 업데이트로 찾아와요")
                                      : "\(profile.room.owner)의 방 · 꾸미기 \(profile.decorDone)/\(profile.room.slots.count)")
                .font(Theme.font(12, .bold)).foregroundStyle(Theme.ink.opacity(0.75))
        }
        .padding(.horizontal, 14).padding(.vertical, 6)
        .background(Capsule().fill(Theme.cream.opacity(0.95)).overlay(Capsule().strokeBorder(Theme.line, lineWidth: 2)))
        .softShadow(6, y: 4, opacity: 0.2)
    }

    @ViewBuilder private var nextRoomButton: some View {
        if profile.roomComplete && profile.hasNextRoom {
            Button {
                withAnimation(.spring(response: 0.4, dampingFraction: 0.7)) { profile.advanceRoom() }
                celebrate += 1
                Sound.play("decor")
            } label: {
                HStack(spacing: 4) { Text("다음 방으로"); Image(systemName: "arrow.right") }.font(Theme.font(16))
            }
            .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep, radius: 16))
            .accessibilityIdentifier("nextRoom")
        }
    }

    @ViewBuilder private var streakBadge: some View {
        if profile.winStreak >= 3 {
            HStack(spacing: 2) { UIIcon(name: "flame", size: 18); Text("\(profile.winStreak)연승").font(Theme.font(15)).foregroundStyle(.white) }
                .padding(.horizontal, 10).padding(.vertical, 5)
                .background(Capsule().fill(Theme.heart).overlay(Capsule().strokeBorder(Theme.line, lineWidth: 2)))
                .softShadow(6, y: 4, opacity: 0.2)
        }
    }

    /// 스타터 팩 (처음 3일): 눌러서 상점으로
    private var starterButton: some View {
        Button { sheet = .shop } label: {
            VStack(spacing: 0) {
                UIIcon(name: "gift", size: 34)
                Text("스타터 팩").font(Theme.font(12))
            }
            .frame(width: 62)
        }
        .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep, radius: 18))
        .overlay(alignment: .topTrailing) {
            Text("한정").font(Theme.font(10)).foregroundStyle(.white)
                .padding(.horizontal, 5).padding(.vertical, 1)
                .background(Capsule().fill(Theme.heart).overlay(Capsule().strokeBorder(Theme.line, lineWidth: 1.5)))
                .offset(x: 8, y: -8)
        }
        .accessibilityIdentifier("starter")
    }

    // MARK: - 도감 · 꾸미기 (오른쪽 세로)

    private var sideButtons: some View {
        VStack(spacing: 14) {
            Button { sheet = .collection } label: {
                VStack(spacing: 0) {
                    UIIcon(name: "collection", size: 32)
                    Text("도감").font(Theme.font(12))
                }
                .frame(width: 46)
            }
            .buttonStyle(.chunky(Theme.sky, Theme.skyDeep, radius: 18))
            .overlay(alignment: .topTrailing) {
                if profile.collectionClaimable { Badge().offset(x: 6, y: -6) }
            }
            .accessibilityIdentifier("collection")

            Button { sheet = .decor } label: {
                VStack(spacing: 0) {
                    UIIcon(name: "decor", size: 32)
                    HStack(spacing: 2) {
                        StarIcon(size: 13)
                        Text("\(profile.stars)").font(Theme.font(13)).monospacedDigit()
                    }
                }
                .frame(width: 46)
            }
            .buttonStyle(.chunky(Theme.lilac, Theme.lilacDeep, radius: 18))
            .overlay(alignment: .topTrailing) {
                if profile.canDecorate { Badge().offset(x: 6, y: -6) }
            }
            .scaleEffect(bounceDecor ? 1.08 : 1)
            .accessibilityIdentifier("decor")
        }
    }

    // MARK: - 오늘의 정리 · 레벨 (한 줄)

    private var playRow: some View {
        HStack(spacing: 10) {
            Button { startDaily() } label: {
                VStack(spacing: 2) {
                    UIIcon(name: "daily", size: 30)
                        .overlay(alignment: .bottomTrailing) {
                            if profile.dailyDone {
                                Image(systemName: "checkmark.circle.fill").font(.system(size: 14, weight: .bold))
                                    .symbolRenderingMode(.palette).foregroundStyle(.white, Theme.mintDeep)
                            }
                        }
                    Text("오늘의 정리").font(Theme.font(14))
                    Text(profile.dailyDone ? "내일 또 만나요" : (profile.dailyStreak > 0 ? "\(profile.dailyStreak)일 연속" : "코인 \(Daily.reward)"))
                        .font(Theme.font(11, .bold))
                }
                .lineLimit(1).minimumScaleFactor(0.7)
                .frame(width: 92)
            }
            .buttonStyle(.chunky(profile.dailyDone ? Color(hex: 0xC9BBAE) : Theme.butter,
                                 profile.dailyDone ? Color(hex: 0xA89A8D) : Theme.butterDeep, radius: 20))
            .disabled(profile.dailyDone)
            .accessibilityIdentifier("daily")

            Button { startLevel() } label: {
                VStack(spacing: 0) {
                    Text("레벨 \(profile.level)").font(Theme.font(30))
                    if LevelSpec.forLevel(profile.level).isHard {
                        Text("어려움 · 보상 2배").font(Theme.font(13))
                    } else {
                        Text("정리하러 가기").font(Theme.font(13))
                    }
                }
                .frame(maxWidth: .infinity, minHeight: 62)
            }
            .buttonStyle(.chunky(LevelSpec.forLevel(profile.level).isHard ? Theme.lilac : Theme.mint,
                                 LevelSpec.forLevel(profile.level).isHard ? Theme.lilacDeep : Theme.mintDeep, radius: 22))
            .scaleEffect(bouncePlay ? 1.03 : 0.98)
            .animation(.easeInOut(duration: 0.9).repeatForever(), value: bouncePlay)
            .accessibilityIdentifier("play")
        }
    }

    // MARK: - 흐름

    private func startLevel() {
        guard profile.canPlay else {
            sheet = .hearts
            return
        }
        session = PlaySession(level: Generator.level(profile.level, room: profile.room), streakTier: Streak.tier(profile.winStreak))
    }

    private func startDaily() {
        guard !profile.dailyDone else { return }
        session = PlaySession(level: Daily.level(day: profile.today, room: profile.room), streakTier: 0)
    }

    private func showAttendanceIfNeeded() {
        guard profile.attendanceAvailable, profile.level > 1, session == nil else { return }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) {
            withAnimation(.spring(response: 0.4, dampingFraction: 0.75)) { attendance = true }
        }
    }

    private func afterLevel(won: Bool) {
        guard won else { return }
        let next = {
            if profile.decorDone == 0 && profile.canDecorate {
                // 첫 꾸미기: 첫 판을 깨자마자 바로 꾸미기 화면을 연다 (정리하면 방이 예뻐진다는 걸 바로 보여 준다)
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { sheet = .decor }
            } else if profile.shouldOfferRemoveAds() {
                sheet = .shop
            } else if profile.canDecorate {
                withAnimation(.spring(response: 0.3, dampingFraction: 0.4).repeatCount(3, autoreverses: true)) { bounceDecor = true }
                DispatchQueue.main.asyncAfter(deadline: .now() + 1) { bounceDecor = false }
            }
        }
        if profile.interstitialDue(lastShown: AdManager.shared.lastInterstitial) {
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { AdManager.shared.showInterstitial(then: next) }
        } else {
            next()
        }
    }

    private func celebrateDecor() {
        sheet = nil
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.35) {
            celebrate += 1
            Sound.play("decor")
            Haptics.success()
            if !profile.notificationsAsked {
                profile.markNotificationsAsked()
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { Notifier.requestPermission() }
            }
        }
    }
}
