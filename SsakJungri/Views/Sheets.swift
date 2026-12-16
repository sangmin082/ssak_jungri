import SwiftUI

/// 시트 공통 틀
struct SheetFrame<Content: View>: View {
    let title: String
    var color: Color = Theme.pink
    @ViewBuilder let content: Content
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        ZStack(alignment: .topTrailing) {
            Theme.cream.ignoresSafeArea()
            ScrollView {
                VStack(spacing: 16) {
                    Ribbon(text: title, color: color).padding(.top, 22)
                    content
                }
                .padding(.horizontal, 18)
                .padding(.bottom, 30)
            }
            Button { dismiss() } label: {
                Image(systemName: "xmark").font(.system(size: 15, weight: .black)).frame(width: 18)
            }
            .buttonStyle(.chunky(Theme.heart, Color(hex: 0xD9425A), radius: 14))
            .padding(14)
            .accessibilityIdentifier("close")
        }
        .presentationDetents([.large])
        .presentationDragIndicator(.visible)
    }
}

// MARK: - 꾸미기

struct DecorSheet: View {
    @EnvironmentObject private var profile: Profile
    @State private var picking: DecorSlot?
    let done: () -> Void

    var body: some View {
        SheetFrame(title: "방 꾸미기", color: Theme.lilac) {
            HStack(spacing: 6) {
                Text("가진 별").font(Theme.font(16, .bold)).foregroundStyle(Theme.ink)
                StarIcon(size: 22)
                Text("\(profile.stars)").font(Theme.font(22)).foregroundStyle(Theme.ink)
            }
            if profile.decorDone == 0 {
                Text("첫 별을 받았어요! 가구 하나를 골라 바꿔 봐요")
                    .font(Theme.font(15)).foregroundStyle(.white)
                    .padding(.horizontal, 14).padding(.vertical, 7)
                    .background(Capsule().fill(Theme.pink).overlay(Capsule().strokeBorder(Theme.line, lineWidth: 2)))
            }
            Text("레벨을 깨고 받은 별로 가구를 하나씩 바꿔요.\n바꾼 가구는 언제든 무료로 다른 스타일로 바꿀 수 있어요.")
                .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.7))
                .multilineTextAlignment(.center)
            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 12) {
                ForEach(profile.room.slots, id: \.id) { slot in
                    slotCell(slot)
                }
            }
        }
        .sheet(item: Binding(get: { picking.map { SlotBox(slot: $0) } }, set: { picking = $0?.slot })) { box in
            StylePicker(slot: box.slot) { style in
                if profile.decorate(box.slot, style: style) {
                    picking = nil
                    done()
                }
            }
            .environmentObject(profile)
        }
    }

    private func slotCell(_ slot: DecorSlot) -> some View {
        let style = profile.style(slot.id)
        let affordable = profile.stars >= slot.cost
        return Button {
            if style > 0 || affordable { picking = slot }
        } label: {
            VStack(spacing: 6) {
                Image(slot.art(room: profile.room.id, style: max(1, style)))
                    .resizable()
                    .aspectRatio(Room.width / Room.height, contentMode: .fit)
                    .frame(height: 96)
                    .background(RoundedRectangle(cornerRadius: 12).fill(Theme.paper))
                    .clipShape(RoundedRectangle(cornerRadius: 12))
                    .saturation(style > 0 ? 1 : 0.2)
                Text(slot.name).font(Theme.font(16)).foregroundStyle(Theme.ink)
                if style > 0 {
                    Label(slot.styleNames[style - 1], systemImage: "checkmark.circle.fill")
                        .font(Theme.font(12, .bold)).foregroundStyle(Theme.mintDeep)
                } else {
                    HStack(spacing: 3) {
                        StarIcon(size: 15)
                        Text("\(slot.cost)").font(Theme.font(15)).foregroundStyle(Theme.ink)
                    }
                    .padding(.horizontal, 10).padding(.vertical, 2)
                    .background(Capsule().fill(affordable ? Theme.butter : Color(hex: 0xEADFD2)))
                    .softShadow(6, y: 4, opacity: 0.2)
                }
            }
            .padding(10)
            .frame(maxWidth: .infinity)
            .background(RoundedRectangle(cornerRadius: 18).fill(.white))
            .overlay(RoundedRectangle(cornerRadius: 18).stroke(affordable && style == 0 ? Theme.lilacDeep : Theme.ink,
                                                               lineWidth: affordable && style == 0 ? 4 : 2.5))
        }
        .buttonStyle(.plain)
        .opacity(style > 0 || affordable ? 1 : 0.65)
    }
}

private struct SlotBox: Identifiable {
    let slot: DecorSlot
    var id: String { slot.id }
}

struct StylePicker: View {
    let slot: DecorSlot
    let choose: (Int) -> Void
    @EnvironmentObject private var profile: Profile
    @State private var selected = 1

    var body: some View {
        SheetFrame(title: "\(slot.name) 고르기", color: Theme.lilac) {
            RoomView(room: profile.room, styles: profile.data.decor[profile.room.id] ?? [:], override: (slot.id, selected))
                .clipShape(RoundedRectangle(cornerRadius: 20))
                .softShadow(6, y: 4, opacity: 0.2)
                .frame(maxHeight: 380)
                .animation(.easeInOut(duration: 0.25), value: selected)
            HStack(spacing: 10) {
                ForEach(1...3, id: \.self) { s in
                    Button { selected = s; Sound.play("tap") } label: {
                        VStack(spacing: 4) {
                            Image(slot.art(room: profile.room.id, style: s))
                                .resizable()
                                .aspectRatio(Room.width / Room.height, contentMode: .fit)
                                .frame(height: 74)
                            Text(slot.styleNames[s - 1]).font(Theme.font(12, .bold)).foregroundStyle(Theme.ink)
                                .lineLimit(1).minimumScaleFactor(0.7)
                        }
                        .padding(6)
                        .frame(maxWidth: .infinity)
                        .background(RoundedRectangle(cornerRadius: 14).fill(selected == s ? Theme.butter.opacity(0.5) : .white))
                        .overlay(RoundedRectangle(cornerRadius: 14).stroke(selected == s ? Theme.butterDeep : Theme.ink,
                                                                           lineWidth: selected == s ? 4 : 2))
                    }
                    .buttonStyle(.plain)
                }
            }
            let first = profile.style(slot.id) == 0
            Button { choose(selected) } label: {
                HStack(spacing: 6) {
                    Text(first ? "이걸로 꾸미기" : "이걸로 바꾸기")
                    if first {
                        StarIcon(size: 20)
                        Text("\(slot.cost)")
                    }
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.chunky())
            .accessibilityIdentifier("chooseStyle")
        }
        .onAppear { selected = max(1, profile.style(slot.id)) }
    }
}

// MARK: - 상점

struct ShopSheet: View {
    @ObservedObject private var store = Store.shared

    var body: some View {
        SheetFrame(title: "상점", color: Theme.butterDeep) {
            if store.starterOffered() {
                StarterCard()
            }
            if !store.adsRemoved {
                VStack(spacing: 10) {
                    HStack(spacing: 10) {
                        UIIcon(name: "noads", size: 46)
                        VStack(alignment: .leading, spacing: 3) {
                            Text("광고 제거").font(Theme.font(20)).foregroundStyle(Theme.ink)
                            Text("배너·전면 광고가 사라지고\n채우기·이어하기·하트를 광고 없이 바로!")
                                .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.75))
                        }
                        Spacer()
                    }
                    Button { Task { await store.purchase(Store.removeAdsID) } } label: {
                        Text(store.price(Store.removeAdsID) ?? "₩3,300").frame(maxWidth: .infinity)
                    }
                    .buttonStyle(.chunky(Theme.pink, Theme.pinkDeep))
                    .disabled(store.isBusy)
                }
                .padding(16)
                .background(RoundedRectangle(cornerRadius: 20).fill(.white))
                .softShadow(6, y: 4, opacity: 0.2)
            } else {
                Label("광고 제거 적용 중", systemImage: "checkmark.seal.fill")
                    .font(Theme.font(17)).foregroundStyle(Theme.mintDeep)
            }

            ForEach(Array(Store.coinPacks.enumerated()), id: \.offset) { i, pack in
                HStack(spacing: 12) {
                    ZStack {
                        ForEach(0..<(i + 1), id: \.self) { k in
                            CoinIcon(size: 30).offset(x: CGFloat(k) * 9 - CGFloat(i) * 4.5, y: CGFloat(k) * -6)
                        }
                    }
                    .frame(width: 54)
                    VStack(alignment: .leading, spacing: 2) {
                        Text("코인 \(pack.coins.formatted())").font(Theme.font(19)).foregroundStyle(Theme.ink)
                        if i > 0 {
                            Text(i == 1 ? "인기" : "최고 이득").font(Theme.font(11)).foregroundStyle(.white)
                                .padding(.horizontal, 6).padding(.vertical, 1)
                                .background(Capsule().fill(i == 1 ? Theme.sky : Theme.heart))
                        }
                    }
                    Spacer()
                    Button { Task { await store.purchase(pack.id) } } label: {
                        Text(store.price(pack.id) ?? ["₩1,500", "₩5,500", "₩11,000"][i]).font(Theme.font(16))
                    }
                    .buttonStyle(.chunky())
                    .disabled(store.isBusy)
                }
                .padding(12)
                .background(RoundedRectangle(cornerRadius: 18).fill(.white))
                .softShadow(6, y: 4, opacity: 0.2)
            }

            Button { Task { await store.restore() } } label: {
                Text("구매 복원").font(Theme.font(15)).foregroundStyle(Theme.ink.opacity(0.7)).underline()
            }
            .disabled(store.isBusy)
        }
        .overlay { if store.isBusy { ProgressView().scaleEffect(1.5) } }
        .alert(noticeText, isPresented: Binding(get: { store.notice != nil }, set: { if !$0 { store.notice = nil } })) {
            Button("확인") { store.notice = nil }
        }
    }

    private var noticeText: String {
        switch store.notice {
        case .purchased: return "광고가 제거되었어요. 고마워요!"
        case .starter: return "스타터 팩 적용! 광고가 사라지고 코인 \(Store.starterCoins.formatted())개와 하트 무제한 \(Store.starterHeartMinutes)분을 받았어요."
        case .coins(let n): return "코인 \(n.formatted())개를 받았어요!"
        case .restored: return "구매를 복원했어요."
        case .nothingToRestore: return "복원할 구매가 없어요."
        case .unavailable: return "지금은 상품 정보를 불러올 수 없어요. 잠시 뒤에 다시 해 주세요."
        case .failed: return "구매하지 못했어요."
        case .pending: return "구매 승인을 기다리고 있어요."
        case nil: return ""
        }
    }
}

/// 스타터 팩 (처음 3일만)
struct StarterCard: View {
    @ObservedObject private var store = Store.shared

    var body: some View {
        VStack(spacing: 10) {
            HStack {
                Text("스타터 팩").font(Theme.font(22)).foregroundStyle(.white)
                Spacer()
                TimelineView(.periodic(from: .now, by: 60)) { ctx in
                    let left = Int(store.starterTimeLeft(now: ctx.date) / 60)
                    Text("\(left / 60)시간 \(left % 60)분 남음").font(Theme.font(12)).foregroundStyle(.white)
                        .padding(.horizontal, 8).padding(.vertical, 3)
                        .background(Capsule().fill(.black.opacity(0.18)))
                }
            }
            HStack(spacing: 14) {
                perk(UIIcon(name: "noads", size: 40), "광고 제거")
                perk(CoinIcon(size: 36), "코인 \(Store.starterCoins.formatted())")
                perk(HeartIcon(size: 36), "하트 무제한\n\(Store.starterHeartMinutes)분")
            }
            Button { Task { await store.purchase(Store.starterID) } } label: {
                HStack(spacing: 6) {
                    Text(store.price(Store.starterID) ?? "₩2,200")
                    Text("처음 3일만").font(Theme.font(12))
                        .padding(.horizontal, 6).padding(.vertical, 2)
                        .background(Capsule().fill(Theme.heart))
                }
                .frame(maxWidth: .infinity)
            }
            .buttonStyle(.chunky(Theme.butter, Theme.butterDeep))
            .disabled(store.isBusy)
        }
        .padding(16)
        .background(
            RoundedRectangle(cornerRadius: 22, style: .continuous)
                .fill(LinearGradient(colors: [Theme.pink, Theme.lilac], startPoint: .topLeading, endPoint: .bottomTrailing))
                .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).strokeBorder(Theme.line, lineWidth: 2.5))
        )
        .softShadow(8, y: 5, opacity: 0.25)
    }

    private func perk(_ icon: some View, _ text: String) -> some View {
        VStack(spacing: 4) {
            icon.frame(height: 42)
            Text(text).font(Theme.font(12)).foregroundStyle(.white).multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 8)
        .background(RoundedRectangle(cornerRadius: 14).fill(.white.opacity(0.22)))
    }
}

// MARK: - 하트

struct HeartsSheet: View {
    @EnvironmentObject private var profile: Profile
    @ObservedObject private var store = Store.shared
    let play: () -> Void

    var body: some View {
        SheetFrame(title: "하트", color: Theme.heart) {
            HStack(spacing: 6) {
                ForEach(0..<Hearts.max, id: \.self) { i in
                    HeartIcon(size: 40).opacity(i < profile.heartsAvailable ? 1 : 0.25)
                }
            }
            Group {
                if let left = profile.unlimitedLeft {
                    Text("하트 무제한 \(clock(left)) 남음")
                } else if let t = profile.timeToNextHeart {
                    Text("다음 하트까지 \(clock(t))")
                } else {
                    Text("하트가 가득해요!")
                }
            }
            .font(Theme.font(18)).foregroundStyle(Theme.ink).monospacedDigit()
            Text("레벨 \(Economy.freeHeartLevels + 1)부터는 실패하고 포기하면 하트가 1개 줄어요.\n깨면 줄지 않아요. 하트는 20분마다 1개씩 차요.")
                .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.7))
                .multilineTextAlignment(.center)
            if profile.heartsAvailable < Hearts.max && profile.unlimitedLeft == nil {
                Button {
                    AdManager.shared.showRewarded { profile.addHearts(1); Sound.play("coin") }
                } label: {
                    HStack { AdBadge(); Text("하트 1개 받기") }.frame(maxWidth: .infinity)
                }
                .buttonStyle(.chunky())
                Button {
                    if profile.spend(Economy.refillHeartsPrice) { profile.refillHearts(); Sound.play("coin") }
                } label: {
                    HStack(spacing: 6) {
                        Text("가득 채우기")
                        CoinIcon(size: 20)
                        Text("\(Economy.refillHeartsPrice)")
                    }
                    .frame(maxWidth: .infinity)
                }
                .buttonStyle(.chunky(Theme.butter, Theme.butterDeep))
                .disabled(profile.coins < Economy.refillHeartsPrice)
                .opacity(profile.coins < Economy.refillHeartsPrice ? 0.5 : 1)
            }
            if profile.canPlay {
                Button(action: play) { Text("레벨 \(profile.level) 하러 가기").frame(maxWidth: .infinity) }
                    .buttonStyle(.chunky(Theme.sky, Theme.skyDeep))
            }
        }
    }
}

// MARK: - 설정

struct SettingsSheet: View {
    @EnvironmentObject private var profile: Profile
    @ObservedObject private var store = Store.shared

    var body: some View {
        SheetFrame(title: "설정", color: Theme.sky) {
            VStack(spacing: 0) {
                toggleRow("효과음", "speaker.wave.2.fill", profile.soundOn) { profile.setSound($0) }
                Divider()
                toggleRow("진동", "iphone.radiowaves.left.and.right", profile.hapticsOn) { profile.setHaptics($0) }
            }
            .padding(.horizontal, 14)
            .background(RoundedRectangle(cornerRadius: 18).fill(.white))
            .softShadow(6, y: 4, opacity: 0.2)

            Button { Task { await store.restore() } } label: { Text("구매 복원").frame(maxWidth: .infinity) }
                .buttonStyle(.chunky(Theme.lilac, Theme.lilacDeep))

            if AdManager.shared.privacyOptionsRequired {
                Button { AdManager.shared.showPrivacyOptions() } label: { Text("광고 개인정보 설정").frame(maxWidth: .infinity) }
                    .buttonStyle(.chunky(Theme.sky, Theme.skyDeep))
            }

            HStack(spacing: 18) {
                Link("개인정보 처리방침", destination: URL(string: "https://sangmin082.github.io/ssak-jungri/privacy.html")!)
                Link("고객 지원", destination: URL(string: "https://sangmin082.github.io/ssak-jungri/")!)
            }
            .font(Theme.font(14, .semibold)).foregroundStyle(Theme.skyDeep).underline()

            VStack(spacing: 4) {
                Text("싹정리 \(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                Text("최고 연승 \(profile.data.bestStreak) · 지금까지 깬 레벨 \(profile.level - 1)")
            }
            .font(Theme.font(13, .semibold)).foregroundStyle(Theme.ink.opacity(0.6))
        }
    }

    private func toggleRow(_ title: String, _ icon: String, _ value: Bool, _ set: @escaping (Bool) -> Void) -> some View {
        Toggle(isOn: Binding(get: { value }, set: set)) {
            Label(title, systemImage: icon).font(Theme.font(17)).foregroundStyle(Theme.ink)
        }
        .tint(Theme.mint)
        .padding(.vertical, 12)
    }
}
