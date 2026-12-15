import SwiftUI

/// 카드 제목 리본
struct Ribbon: View {
    let text: String
    var color: Color = Theme.pink
    var body: some View {
        Text(text)
            .font(Theme.font(24))
            .foregroundStyle(.white)
            .shadow(color: Theme.ink, radius: 0, x: 0, y: 2)
            .padding(.horizontal, 26).padding(.vertical, 8)
            .background(Capsule().fill(color))
            .overlay(Capsule().stroke(Theme.ink, lineWidth: 3.5))
    }
}

// MARK: - 실패

struct FailCard: View {
    @ObservedObject var model: PlayModel
    @EnvironmentObject private var profile: Profile
    let giveUp: () -> Void

    var body: some View {
        VStack(spacing: 14) {
            Ribbon(text: "보관함이 꽉 찼어요!", color: Theme.heart)
                .padding(.top, -26)
            Text("아깝다! 상자 \(model.boxesLeft)개만 더 채우면 돼요")
                .font(Theme.font(17, .bold))
                .foregroundStyle(Theme.ink)
                .multilineTextAlignment(.center)
            HStack(spacing: 4) {
                ForEach(0..<min(model.boxesLeft, 8), id: \.self) { _ in
                    Image(systemName: "shippingbox.fill").font(.system(size: 20)).foregroundStyle(Theme.sky)
                }
            }
            if !model.adContinueUsed {
                Button { model.continueWithAd() } label: {
                    HStack { AdBadge(); Text("보관함 3칸 비우고 계속") }
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.chunky())
                .accessibilityIdentifier("continueAd")
            }
            if model.canContinueWithCoins {
                Button { model.continueWithCoins() } label: {
                    HStack(spacing: 6) {
                        Text("보관함 +1칸")
                        CoinIcon(size: 20)
                        Text("\(Economy.continueSlotPrice)")
                    }
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.chunky(Theme.butter, Theme.butterDeep))
                .disabled(profile.coins < Economy.continueSlotPrice)
                .opacity(profile.coins < Economy.continueSlotPrice ? 0.5 : 1)
            }
            Button(action: giveUp) {
                HStack(spacing: 6) {
                    Text("포기하기")
                    if model.costsHeart {
                        HeartIcon(size: 16)
                        Text("-1")
                    }
                }
                .font(Theme.font(16))
                .foregroundStyle(Theme.ink.opacity(0.7))
            }
            .padding(.top, 2)
            .accessibilityIdentifier("giveUp")
        }
        .padding(22)
        .padding(.top, 10)
        .card()
        .padding(28)
    }
}

// MARK: - 클리어

struct WinBanner: View {
    @State private var pop = false
    var body: some View {
        VStack(spacing: 6) {
            Text("싹 정리 완료!")
                .font(Theme.font(40))
                .foregroundStyle(.white)
                .shadow(color: Theme.ink, radius: 0, x: 0, y: 4)
                .shadow(color: Theme.ink, radius: 0, x: 3, y: 0)
                .shadow(color: Theme.ink, radius: 0, x: -3, y: 0)
            Text("✨ 반짝반짝 ✨").font(Theme.font(20)).foregroundStyle(Theme.ink)
        }
        .scaleEffect(pop ? 1 : 0.3)
        .rotationEffect(.degrees(pop ? -3 : 8))
        .onAppear { withAnimation(.spring(response: 0.45, dampingFraction: 0.5)) { pop = true } }
        .allowsHitTesting(false)
    }
}

struct ResultCard: View {
    @ObservedObject var model: PlayModel
    @EnvironmentObject private var profile: Profile
    @State private var shownStars = 0
    let next: () -> Void

    var body: some View {
        VStack(spacing: 14) {
            Ribbon(text: model.isDaily ? "오늘의 정리 완료!" : "레벨 \(model.level.number) 클리어!", color: Theme.mint)
                .padding(.top, -26)
            HStack(spacing: 10) {
                ForEach(1...3, id: \.self) { i in
                    StarIcon(size: i == 2 ? 58 : 46, filled: i <= shownStars)
                        .offset(y: i == 2 ? -8 : 0)
                        .scaleEffect(i <= shownStars ? 1 : 0.85)
                        .animation(.spring(response: 0.3, dampingFraction: 0.45), value: shownStars)
                }
            }
            .padding(.top, 6)
            HStack(spacing: 18) {
                reward(icon: AnyView(StarIcon(size: 26)), text: "+\(model.earnedStars)")
                reward(icon: AnyView(CoinIcon(size: 26)), text: "+\(model.earnedCoins * (model.doubled ? 2 : 1))")
            }
            if model.weeklyBonus {
                HStack(spacing: 6) {
                    Image(systemName: "flame.fill").foregroundStyle(Theme.heart)
                    Text("7일 연속! 보너스 코인 \(Daily.weeklyBonus)").font(Theme.font(14, .bold)).foregroundStyle(Theme.ink)
                }
                .padding(8)
                .background(RoundedRectangle(cornerRadius: 12).fill(Theme.paper))
            }
            if model.newCollected > 0 {
                HStack(spacing: 6) {
                    Image(systemName: "book.fill").foregroundStyle(Theme.lilacDeep)
                    Text("도감에 새 물건 \(model.newCollected)개 등록!").font(Theme.font(14, .bold)).foregroundStyle(Theme.ink)
                }
            }
            if model.chest {
                HStack(spacing: 6) {
                    Image(systemName: "gift.fill").foregroundStyle(Theme.pink)
                    Text("레벨 상자: 코인 100 + 하트 무제한 30분").font(Theme.font(14, .bold)).foregroundStyle(Theme.ink)
                }
                .padding(8)
                .background(RoundedRectangle(cornerRadius: 12).fill(Theme.paper))
            }
            if !model.doubled {
                Button { model.doubleCoins() } label: {
                    HStack { AdBadge(); Text("코인 2배 받기") }.frame(maxWidth: .infinity)
                }
                .buttonStyle(.chunky(Theme.butter, Theme.butterDeep))
                .accessibilityIdentifier("double")
            }
            Button(action: next) {
                Text("계속").frame(maxWidth: .infinity)
            }
            .buttonStyle(.chunky())
            .accessibilityIdentifier("continue")
        }
        .padding(22)
        .padding(.top, 10)
        .card()
        .padding(28)
        .onAppear {
            for i in 1...model.earnedStars {
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.25 * Double(i)) {
                    shownStars = i
                    Sound.pop(combo: i * 2)
                    Haptics.tap()
                }
            }
        }
    }

    private func reward(icon: AnyView, text: String) -> some View {
        HStack(spacing: 6) {
            icon
            Text(text).font(Theme.font(24)).foregroundStyle(Theme.ink).monospacedDigit()
        }
        .padding(.horizontal, 14).padding(.vertical, 6)
        .background(Capsule().fill(Theme.paper))
        .overlay(Capsule().stroke(Theme.ink, lineWidth: 2.5))
    }
}

// MARK: - 일시정지

struct PauseCard: View {
    @ObservedObject var model: PlayModel
    @EnvironmentObject private var profile: Profile
    let close: () -> Void
    let quit: () -> Void

    var body: some View {
        VStack(spacing: 14) {
            Ribbon(text: "잠깐 쉬기", color: Theme.sky).padding(.top, -26)
            HStack(spacing: 12) {
                toggle("speaker.wave.2.fill", "speaker.slash.fill", profile.soundOn) { profile.setSound(!profile.soundOn) }
                toggle("iphone.radiowaves.left.and.right", "iphone.slash", profile.hapticsOn) { profile.setHaptics(!profile.hapticsOn) }
            }
            Button(action: close) { Text("계속하기").frame(maxWidth: .infinity) }
                .buttonStyle(.chunky())
            Button(action: quit) {
                HStack(spacing: 6) {
                    Text("그만하기")
                    if model.tapped && model.costsHeart {
                        HeartIcon(size: 16)
                        Text("-1")
                    }
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep))
            .accessibilityIdentifier("quit")
        }
        .padding(22)
        .padding(.top, 10)
        .card()
        .padding(40)
    }

    private func toggle(_ on: String, _ off: String, _ value: Bool, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: value ? on : off).font(.system(size: 22, weight: .bold)).frame(width: 30)
        }
        .buttonStyle(.chunky(value ? Theme.lilac : Color(hex: 0xC9BBAE), value ? Theme.lilacDeep : Color(hex: 0xA89A8D), radius: 16))
    }
}
