import SwiftUI

struct PlayView: View {
    @StateObject private var model: PlayModel
    @EnvironmentObject private var profile: Profile
    @State private var paused = false
    @State private var shop = false
    let onExit: (_ won: Bool) -> Void

    init(level: Level, streakTier: Int, onExit: @escaping (_ won: Bool) -> Void) {
        _model = StateObject(wrappedValue: PlayModel(level: level, streakTier: streakTier))
        self.onExit = onExit
    }

    var body: some View {
        ZStack {
            LinearGradient(colors: [Color(hex: 0xFCE3D3), Color(hex: 0xF6D2C0)], startPoint: .top, endPoint: .bottom)
                .ignoresSafeArea()
            VStack(spacing: 10) {
                topBar
                boxesRow
                trayRow
                roomArea
            }
            .padding(.horizontal, 10)
            .padding(.top, 4)

            flyersLayer
            comboLayer
            overlays
        }
        .coordinateSpace(name: "play")
        .sheet(isPresented: $shop) { ShopSheet() }
    }

    // MARK: - 위

    private var topBar: some View {
        HStack(spacing: 8) {
            Button { paused = true } label: {
                Image(systemName: "pause.fill").font(.system(size: 18, weight: .black))
            }
            .buttonStyle(.chunky(Theme.sky, Theme.skyDeep, radius: 14))
            .accessibilityIdentifier("pause")

            VStack(alignment: .leading, spacing: 3) {
                HStack(spacing: 6) {
                    Text(model.title).font(Theme.font(20)).foregroundStyle(Theme.ink)
                    if model.level.spec.isHard {
                        Text("어려움").font(Theme.font(12)).foregroundStyle(.white)
                            .padding(.horizontal, 7).padding(.vertical, 2)
                            .background(Capsule().fill(Theme.lilacDeep))
                    }
                }
                ProgressBar(value: model.game.progress)
                    .frame(height: 12)
            }
            Spacer(minLength: 4)
            Pill(icon: CoinIcon(size: 20), text: "\(profile.coins)") { shop = true }
        }
    }

    // MARK: - 상자

    private var boxesRow: some View {
        HStack(spacing: 8) {
            ForEach(0..<GameState.boxSlots, id: \.self) { slot in
                Group {
                    if slot == 2 && !model.game.thirdBoxUnlocked {
                        LockedBoxView(price: Economy.thirdBoxPrice) { model.buyThirdBox() }
                    } else {
                        OrderBoxView(box: model.boxes[slot], name: model.boxes[slot].map { model.categoryName($0.category) },
                                     canFill: model.canFill && model.boxes[slot] != nil && !model.isTutorial) {
                            model.fill(slot: slot)
                        }
                    }
                }
                .frame(maxWidth: .infinity)
                .reportFrame { model.boxFrames[slot] = $0 }
            }
        }
        .frame(height: 112)
    }

    // MARK: - 보관함

    private var trayRow: some View {
        HStack(spacing: 5) {
            ForEach(0..<GameState.maxTray, id: \.self) { i in
                Group {
                    if i < model.game.trayCapacity {
                        TraySlot(art: i < model.tray.count ? model.level.items[model.tray[i]].art : nil)
                    } else {
                        Button { model.buyTraySlot() } label: {
                            VStack(spacing: 1) {
                                Image(systemName: "lock.fill").font(.system(size: 11, weight: .black))
                                HStack(spacing: 2) {
                                    CoinIcon(size: 11)
                                    Text("\(Economy.traySlotPrice)").font(Theme.font(11))
                                }
                            }
                            .foregroundStyle(Theme.ink)
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                            .background(RoundedRectangle(cornerRadius: 10).fill(Theme.butter))
                            .overlay(RoundedRectangle(cornerRadius: 10).stroke(Theme.ink, lineWidth: 2.5))
                        }
                        .disabled(!model.canBuyTraySlot || i != model.game.trayCapacity)
                        .opacity(i == model.game.trayCapacity ? 1 : 0.55)
                    }
                }
                .aspectRatio(1, contentMode: .fit)
                .reportFrame { model.trayFrames[i] = $0 }
            }
        }
        .padding(7)
        .background(RoundedRectangle(cornerRadius: 18).fill(Theme.sky))
        .overlay(RoundedRectangle(cornerRadius: 18).stroke(Theme.ink, lineWidth: 3))
        .modifier(Shake(amount: CGFloat(model.trayShake)))
        .animation(.linear(duration: 0.4), value: model.trayShake)
    }

    // MARK: - 방

    private var roomArea: some View {
        GeometryReader { geo in
            let scale = min(geo.size.width / Room.width, geo.size.height / Room.height)
            let w = Room.width * scale, h = Room.height * scale
            ZStack(alignment: .topLeading) {
                RoomView(room: profile.room, styles: profile.data.decor[profile.room.id] ?? [:])
                    .frame(width: w, height: h)
                ItemsLayer(model: model, scale: scale)
                    .frame(width: w, height: h)
                if model.phase == .won { Sparkles().frame(width: w, height: h).allowsHitTesting(false) }
            }
            .frame(width: w, height: h)
            .clipShape(RoundedRectangle(cornerRadius: 22, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).stroke(Theme.ink, lineWidth: 3))
            .contentShape(Rectangle())
            .gesture(SpatialTapGesture().onEnded { value in
                model.tap(at: CGPoint(x: value.location.x / scale, y: value.location.y / scale))
            })
            .reportFrame { model.roomFrame = $0 }
            .overlay(alignment: .bottomTrailing) { boosterButton.padding(10) }
            .overlay(alignment: .top) { toastView.padding(.top, 10) }
            .position(x: geo.size.width / 2, y: h / 2)
        }
        .padding(.bottom, 6)
    }

    private var boosterButton: some View {
        Button { model.useHint() } label: {
            VStack(spacing: 0) {
                Image(systemName: "magnifyingglass").font(.system(size: 20, weight: .black))
                if model.freeHints > 0 {
                    Text("무료").font(Theme.font(11))
                } else {
                    HStack(spacing: 2) { CoinIcon(size: 11); Text("\(Economy.hintPrice)").font(Theme.font(11)) }
                }
            }
            .frame(width: 34)
        }
        .buttonStyle(.chunky(Theme.lilac, Theme.lilacDeep, radius: 16))
        .opacity(model.phase == .playing && !model.isTutorial ? 1 : 0)
        .accessibilityIdentifier("hint")
    }

    @ViewBuilder private var toastView: some View {
        if let toast = model.toast {
            Text(toast)
                .font(Theme.font(16))
                .foregroundStyle(Theme.ink)
                .padding(.horizontal, 16).padding(.vertical, 9)
                .background(Capsule().fill(Theme.cream))
                .overlay(Capsule().stroke(Theme.ink, lineWidth: 3))
                .transition(.move(edge: .top).combined(with: .opacity))
                .allowsHitTesting(false)
        }
    }

    // MARK: - 날아가는 물건과 콤보

    private var flyersLayer: some View {
        ZStack {
            ForEach(model.flyers) { f in
                FlyerView(flyer: f) { model.flyerDone(f.id) }
            }
            ForEach(model.puffs) { p in
                PuffView(puff: p) { model.puffDone(p.id) }
            }
        }
        .allowsHitTesting(false)
    }

    private var comboLayer: some View {
        ZStack {
            if let c = model.combo {
                ComboLabel(pop: c).id(c.id)
            }
        }
        .allowsHitTesting(false)
    }

    // MARK: - 덮개 화면

    @ViewBuilder private var overlays: some View {
        if model.phase == .failed {
            Dim()
            FailCard(model: model) {
                if !model.isDaily { profile.loseLevel(model.level.number) }
                onExit(false)
            }
            .transition(.scale.combined(with: .opacity))
        }
        if model.phase == .won {
            WinBanner().transition(.scale.combined(with: .opacity))
        }
        if model.phase == .result {
            Dim()
            ResultCard(model: model) { onExit(true) }
                .transition(.scale.combined(with: .opacity))
        }
        if paused {
            Dim().onTapGesture { paused = false }
            PauseCard(model: model, close: { paused = false }) {
                if model.tapped && !model.isDaily { profile.loseLevel(model.level.number) }
                onExit(false)
            }
            .transition(.scale.combined(with: .opacity))
        }
    }
}

// MARK: - 방 위의 물건

struct ItemsLayer: View {
    @ObservedObject var model: PlayModel
    let scale: CGFloat

    var body: some View {
        ZStack(alignment: .topLeading) {
            ForEach(model.level.items) { item in
                if model.game.canTap(item.id) {
                    ItemSprite(item: item, scale: scale, highlighted: model.hintItem == item.id,
                               dusty: model.game.dusty.contains(item.id))
                        .transition(.scale(scale: 0.3).combined(with: .opacity))
                }
            }
        }
        .allowsHitTesting(false)
    }
}

struct ItemSprite: View {
    let item: PlacedItem
    let scale: CGFloat
    var highlighted = false
    var dusty = false
    @State private var pulse = false

    var body: some View {
        let f = ItemMasks.shared.frame(for: item)
        let side = item.size * scale
        Image(item.art)
            .resizable()
            .interpolation(.high)
            .frame(width: side, height: side)
            .saturation(dusty ? 0 : 1)
            .opacity(dusty ? 0.45 : 1)
            .overlay {
                if dusty {
                    Image("item_dust_1").resizable().interpolation(.high)
                        .scaleEffect(1.08, anchor: .bottom)
                        .transition(.scale(scale: 1.6).combined(with: .opacity))
                }
            }
            .animation(.easeOut(duration: 0.25), value: dusty)
            .shadow(color: Theme.ink.opacity(0.22), radius: 0, x: 0, y: 2)
            .background {
                if highlighted {
                    Circle()
                        .fill(Color.white.opacity(0.75))
                        .overlay(Circle().stroke(Theme.butter, lineWidth: 5))
                        .scaleEffect(pulse ? 1.15 : 0.9)
                        .onAppear { withAnimation(.easeInOut(duration: 0.55).repeatForever()) { pulse = true } }
                }
            }
            .scaleEffect(highlighted && pulse ? 1.08 : 1, anchor: f.anchor)
            .rotationEffect(.degrees(item.rotation), anchor: f.anchor)
            .position(x: (f.origin.x + item.size / 2) * scale, y: (f.origin.y + item.size / 2) * scale)
    }
}

// MARK: - 부품

struct OrderBoxView: View {
    let box: BoxUI?
    let name: String?
    let canFill: Bool
    let onFill: () -> Void
    @State private var squash = false

    var body: some View {
        ZStack(alignment: .top) {
            // 상자 몸통
            VStack(spacing: 0) {
                RoundedRectangle(cornerRadius: 8).fill(Theme.skyDeep)
                    .frame(height: 14)
                    .overlay(RoundedRectangle(cornerRadius: 8).stroke(Theme.ink, lineWidth: 3))
                    .padding(.horizontal, -3)
                    .rotationEffect(.degrees(box?.closing == true ? 0 : 0))
                    .offset(y: box?.closing == true ? 8 : 0)
                ZStack {
                    RoundedRectangle(cornerRadius: 14).fill(Theme.sky)
                    RoundedRectangle(cornerRadius: 14).fill(.white.opacity(0.18)).padding(5).offset(y: -18).frame(height: 20)
                    if let box, let name {
                        VStack(spacing: 4) {
                            Text(name)
                                .font(Theme.font(17))
                                .foregroundStyle(.white)
                                .shadow(color: Theme.ink, radius: 0, x: 0, y: 2)
                                .lineLimit(1).minimumScaleFactor(0.6)
                            Text("\(box.have)/\(box.need)")
                                .font(Theme.font(16))
                                .foregroundStyle(.white)
                                .monospacedDigit()
                                .padding(.horizontal, 12).padding(.vertical, 2)
                                .background(Capsule().fill(Theme.ink.opacity(0.85)))
                            HStack(spacing: 3) {
                                ForEach(0..<box.need, id: \.self) { i in
                                    Circle().fill(i < box.have ? Theme.butter : .white.opacity(0.35))
                                        .overlay(Circle().stroke(Theme.ink, lineWidth: 1.5))
                                        .frame(width: 8, height: 8)
                                }
                            }
                        }
                        .padding(.horizontal, 4)
                    } else {
                        Image(systemName: "sparkles").font(.system(size: 22, weight: .bold)).foregroundStyle(.white.opacity(0.8))
                    }
                    if box?.closing == true {
                        RoundedRectangle(cornerRadius: 14).fill(Theme.butter)
                        Image(systemName: "checkmark").font(.system(size: 34, weight: .black)).foregroundStyle(.white)
                            .shadow(color: Theme.ink, radius: 0, x: 0, y: 2)
                    }
                }
                .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.ink, lineWidth: 3))
            }
            .padding(.top, 20)
            .scaleEffect(x: squash ? 1.08 : 1, y: squash ? 0.92 : 1, anchor: .bottom)

            if canFill, box?.closing != true {
                Button(action: onFill) {
                    HStack(spacing: 3) {
                        Text("채우기").font(Theme.font(12))
                        AdBadge()
                    }
                    .foregroundStyle(.white)
                    .padding(.horizontal, 8).padding(.vertical, 3)
                    .background(Capsule().fill(Theme.butterDeep))
                    .overlay(Capsule().stroke(Theme.ink, lineWidth: 2.5))
                }
            }
        }
        .onChange(of: box?.bounce ?? 0) { _, _ in
            withAnimation(.spring(response: 0.12, dampingFraction: 0.4)) { squash = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.12) {
                withAnimation(.spring(response: 0.3, dampingFraction: 0.45)) { squash = false }
            }
        }
    }
}

struct LockedBoxView: View {
    let price: Int
    let buy: () -> Void
    var body: some View {
        Button(action: buy) {
            VStack(spacing: 6) {
                Image(systemName: "lock.fill").font(.system(size: 20, weight: .black)).foregroundStyle(Theme.ink)
                HStack(spacing: 3) {
                    CoinIcon(size: 16)
                    Text("\(price)").font(Theme.font(15)).foregroundStyle(Theme.ink)
                }
                .padding(.horizontal, 8).padding(.vertical, 3)
                .background(Capsule().fill(Theme.butter))
                .overlay(Capsule().stroke(Theme.ink, lineWidth: 2.5))
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(RoundedRectangle(cornerRadius: 14).fill(Color(hex: 0xA9C9EE)))
            .overlay(RoundedRectangle(cornerRadius: 14).stroke(Theme.ink, lineWidth: 3))
            .padding(.top, 20)
        }
        .buttonStyle(.plain)
    }
}

struct TraySlot: View {
    let art: String?
    var body: some View {
        ZStack {
            RoundedRectangle(cornerRadius: 10).fill(Color(hex: 0xF4E1E1))
            RoundedRectangle(cornerRadius: 10).stroke(Theme.ink.opacity(0.5), lineWidth: 2)
            if let art {
                Image(art).resizable().interpolation(.high).padding(3)
                    .transition(.scale.combined(with: .opacity))
            }
        }
        .animation(.spring(response: 0.25, dampingFraction: 0.6), value: art)
    }
}

struct ProgressBar: View {
    let value: Double
    var body: some View {
        GeometryReader { g in
            ZStack(alignment: .leading) {
                Capsule().fill(Theme.cream)
                Capsule().fill(Theme.mint)
                    .frame(width: max(12, g.size.width * value))
                    .animation(.spring(response: 0.4), value: value)
                Capsule().stroke(Theme.ink, lineWidth: 2.5)
            }
        }
    }
}

/// 포물선으로 날아가 작아지며 상자/보관함에 쏙
struct FlyerView: View {
    let flyer: Flyer
    let done: () -> Void
    @State private var t: CGFloat = 0

    var body: some View {
        Image(flyer.art)
            .resizable()
            .frame(width: flyer.fromSize, height: flyer.fromSize)
            .modifier(ArcFly(t: t, flyer: flyer))
            .onAppear {
                withAnimation(.easeIn(duration: flyer.duration)) { t = 1 }
                DispatchQueue.main.asyncAfter(deadline: .now() + flyer.duration + 0.02) { done() }
            }
    }
}

struct ArcFly: ViewModifier, Animatable {
    var t: CGFloat
    let flyer: Flyer
    var animatableData: CGFloat {
        get { t }
        set { t = newValue }
    }

    func body(content: Content) -> some View {
        let a = flyer.from, b = flyer.to
        // 위로 솟았다가 떨어지는 2차 베지어
        let control = CGPoint(x: (a.x + b.x) / 2 + (a.x - b.x) * 0.15, y: min(a.y, b.y) - 70)
        let u = 1 - t
        let x = u * u * a.x + 2 * u * t * control.x + t * t * b.x
        let y = u * u * a.y + 2 * u * t * control.y + t * t * b.y
        let pop = t < 0.15 ? 1 + t * 1.2 : 1.18 - (1.18 - flyer.toSize / max(1, flyer.fromSize)) * ((t - 0.15) / 0.85)
        return content
            .scaleEffect(pop)
            .rotationEffect(.degrees(flyer.rotation * Double(u)))
            .position(x: x, y: y)
    }
}

/// 먼지 털기·상자 열기 연출: 회색 먼지 알갱이가 퍼지며 사라진다
struct PuffView: View {
    let puff: Puff
    let done: () -> Void
    @State private var go = false

    var body: some View {
        ZStack {
            ForEach(0..<8, id: \.self) { i in
                let a = Double(i) / 8 * 2 * .pi
                Circle()
                    .fill(i % 2 == 0 ? Color(hex: 0xD9D0C6) : .white)
                    .overlay(Circle().stroke(Theme.ink.opacity(0.4), lineWidth: 1.5))
                    .frame(width: puff.size * 0.22, height: puff.size * 0.22)
                    .offset(x: go ? cos(a) * puff.size * 0.6 : 0, y: go ? sin(a) * puff.size * 0.45 : 0)
                    .scaleEffect(go ? 0.3 : 1)
            }
            Image(systemName: "sparkles").font(.system(size: puff.size * 0.35, weight: .bold))
                .foregroundStyle(Theme.butter).scaleEffect(go ? 1.2 : 0.2)
        }
        .opacity(go ? 0 : 1)
        .position(puff.at)
        .onAppear {
            withAnimation(.easeOut(duration: 0.5)) { go = true }
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.55) { done() }
        }
    }
}

struct ComboLabel: View {
    let pop: ComboPop
    @State private var up = false
    var body: some View {
        Text("콤보 ×\(pop.combo)")
            .font(Theme.font(pop.combo >= 5 ? 26 : 21))
            .foregroundStyle(pop.combo >= 5 ? Theme.butter : .white)
            .shadow(color: Theme.ink, radius: 0, x: 0, y: 2)
            .shadow(color: Theme.ink, radius: 0, x: 2, y: 0)
            .shadow(color: Theme.ink, radius: 0, x: -2, y: 0)
            .shadow(color: Theme.ink, radius: 0, x: 0, y: -2)
            .scaleEffect(up ? 1 : 0.4)
            .opacity(up ? 0 : 1)
            .position(x: pop.at.x, y: pop.at.y - (up ? 60 : 10))
            .onAppear { withAnimation(.easeOut(duration: 0.9)) { up = true } }
    }
}

struct Shake: GeometryEffect {
    var amount: CGFloat
    var animatableData: CGFloat {
        get { amount }
        set { amount = newValue }
    }
    func effectValue(size: CGSize) -> ProjectionTransform {
        ProjectionTransform(CGAffineTransform(translationX: 9 * sin(amount * .pi * 6), y: 0))
    }
}

struct Dim: View {
    var body: some View {
        Color.black.opacity(0.45).ignoresSafeArea().transition(.opacity)
    }
}

/// 클리어 직후 반짝임
struct Sparkles: View {
    @State private var go = false
    private let dots: [(CGFloat, CGFloat, CGFloat, Double)] = (0..<26).map { i in
        let r = Double(i)
        return (CGFloat((sin(r * 12.9898) * 43758.5453).truncatingRemainder(dividingBy: 1)).magnitude,
                CGFloat((sin(r * 78.233) * 12345.6789).truncatingRemainder(dividingBy: 1)).magnitude,
                CGFloat(14 + (i % 5) * 6), Double(i % 7) * 0.08)
    }
    var body: some View {
        GeometryReader { g in
            ForEach(0..<dots.count, id: \.self) { i in
                let d = dots[i]
                Image(systemName: "sparkle")
                    .font(.system(size: d.2, weight: .black))
                    .foregroundStyle(i % 3 == 0 ? Theme.butter : .white)
                    .shadow(color: Theme.butterDeep, radius: 4)
                    .scaleEffect(go ? 1 : 0.1)
                    .opacity(go ? 1 : 0)
                    .rotationEffect(.degrees(go ? 90 : 0))
                    .position(x: d.0 * g.size.width, y: d.1 * g.size.height)
                    .animation(.spring(response: 0.5, dampingFraction: 0.5).delay(d.3), value: go)
            }
        }
        .onAppear { go = true }
    }
}

extension View {
    /// 이 뷰의 "play" 좌표계 위치를 알려 준다
    func reportFrame(_ report: @escaping (CGRect) -> Void) -> some View {
        background(GeometryReader { g in
            Color.clear
                .onAppear { report(g.frame(in: .named("play"))) }
                .onChange(of: g.frame(in: .named("play"))) { _, f in report(f) }
        })
    }
}
