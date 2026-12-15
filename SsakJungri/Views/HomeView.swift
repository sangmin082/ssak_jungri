import SwiftUI

struct PlaySession: Identifiable {
    let id = UUID()
    let level: Int
    let streakTier: Int
}

enum HomeSheet: String, Identifiable {
    case decor, shop, hearts, settings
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

    var body: some View {
        ZStack {
            LinearGradient(colors: [Color(hex: 0xFCE3D3), Color(hex: 0xF3C9B5)], startPoint: .top, endPoint: .bottom)
                .ignoresSafeArea()
            VStack(spacing: 12) {
                topBar
                roomCard
                Spacer(minLength: 0)
                bottomButtons
                BannerAd()
            }
            .padding(.horizontal, 14)
            .padding(.top, 6)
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
            }
        }
        .onAppear { bouncePlay = true }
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
            Spacer()
            if !store.adsRemoved {
                Button { sheet = .shop } label: {
                    Image(systemName: "nosign").font(.system(size: 17, weight: .black)).frame(width: 22)
                }
                .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep, radius: 14))
            }
            Button { sheet = .settings } label: {
                Image(systemName: "gearshape.fill").font(.system(size: 18, weight: .black)).frame(width: 22)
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

    private var roomCard: some View {
        VStack(spacing: 8) {
            ZStack {
                RoomView(room: profile.room, styles: profile.data.decor[profile.room.id] ?? [:])
                if celebrate > 0 { Sparkles().id(celebrate).allowsHitTesting(false) }
            }
            .clipShape(RoundedRectangle(cornerRadius: 24, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 24, style: .continuous).stroke(Theme.ink, lineWidth: 4))
            .overlay(alignment: .top) {
                VStack(spacing: 2) {
                    Text(profile.room.name).font(Theme.font(18)).foregroundStyle(Theme.ink)
                    Text(profile.roomComplete ? "🎉 방 완성! 새 방은 업데이트로 찾아와요"
                                              : "\(profile.room.owner)의 방 · 꾸미기 \(profile.decorDone)/\(profile.room.slots.count)")
                        .font(Theme.font(12, .bold)).foregroundStyle(Theme.ink.opacity(0.75))
                }
                .padding(.horizontal, 14).padding(.vertical, 6)
                .background(Capsule().fill(Theme.cream.opacity(0.95)))
                .overlay(Capsule().stroke(Theme.ink, lineWidth: 3))
                .padding(.top, 10)
            }
            .overlay(alignment: .bottomLeading) {
                if profile.winStreak >= 3 {
                    Text("🔥 \(profile.winStreak)연승").font(Theme.font(15)).foregroundStyle(.white)
                        .padding(.horizontal, 10).padding(.vertical, 5)
                        .background(Capsule().fill(Theme.heart))
                        .overlay(Capsule().stroke(Theme.ink, lineWidth: 2.5))
                        .padding(10)
                }
            }
        }
    }

    // MARK: - 아래 버튼

    private var bottomButtons: some View {
        HStack(spacing: 12) {
            Button { sheet = .decor } label: {
                VStack(spacing: 2) {
                    Image(systemName: "paintbrush.pointed.fill").font(.system(size: 22, weight: .black))
                    HStack(spacing: 3) {
                        StarIcon(size: 15)
                        Text("\(profile.stars)").font(Theme.font(15)).monospacedDigit()
                    }
                }
                .frame(width: 70)
            }
            .buttonStyle(.chunky(Theme.lilac, Theme.lilacDeep, radius: 20))
            .overlay(alignment: .topTrailing) {
                if profile.canDecorate {
                    Text("!").font(Theme.font(16)).foregroundStyle(.white)
                        .frame(width: 24, height: 24)
                        .background(Circle().fill(Theme.heart))
                        .overlay(Circle().stroke(Theme.ink, lineWidth: 2.5))
                        .offset(x: 8, y: -8)
                }
            }
            .scaleEffect(bounceDecor ? 1.08 : 1)
            .accessibilityIdentifier("decor")

            Button { startLevel() } label: {
                VStack(spacing: 0) {
                    Text("레벨 \(profile.level)").font(Theme.font(28))
                    if LevelSpec.forLevel(profile.level).isHard {
                        Text("어려움 · 보상 2배").font(Theme.font(13))
                    } else {
                        Text("정리하러 가기").font(Theme.font(13))
                    }
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.chunky(LevelSpec.forLevel(profile.level).isHard ? Theme.lilac : Theme.mint,
                                 LevelSpec.forLevel(profile.level).isHard ? Theme.lilacDeep : Theme.mintDeep, radius: 22))
            .scaleEffect(bouncePlay ? 1.03 : 0.98)
            .animation(.easeInOut(duration: 0.9).repeatForever(), value: bouncePlay)
            .accessibilityIdentifier("play")
        }
        .padding(.bottom, 6)
    }

    // MARK: - 흐름

    private func startLevel() {
        guard profile.canPlay else {
            sheet = .hearts
            return
        }
        session = PlaySession(level: profile.level, streakTier: Streak.tier(profile.winStreak))
    }

    private func afterLevel(won: Bool) {
        guard won else { return }
        let next = {
            if profile.shouldOfferRemoveAds() {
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
        }
    }
}
