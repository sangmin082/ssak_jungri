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
            Backdrop()
            // 방 그림이 화면을 꽉 채우고, 끌어서 옮기거나 두 손가락으로 확대할 수 있다
            roomCanvas
            // 방 위에 떠 있는 화면 부품
            VStack(spacing: 6) {
                topBar
                boxesRow
                toastView
                Spacer(minLength: 0)
                HStack { Spacer(); boosterButton }
                trayRow
            }
            .padding(.horizontal, 10)
            .padding(.top, 4)
            .padding(.bottom, 4)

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
                Image(systemName: "pause.fill").font(.system(size: 17, weight: .black))
                    .frame(width: 22)
            }
            .buttonStyle(.chunky(Theme.sky, Theme.skyDeep, radius: 16))
            .accessibilityIdentifier("pause")

            VStack(alignment: .leading, spacing: 3) {
                HStack(spacing: 6) {
                    Text(model.title).font(Theme.font(20)).foregroundStyle(Theme.ink)
                    if model.level.spec.isHard {
                        Text("어려움").font(Theme.font(12)).foregroundStyle(.white)
                            .padding(.horizontal, 7).padding(.vertical, 2)
                            .background(Capsule().fill(LinearGradient(colors: [Theme.lilac, Theme.lilacDeep], startPoint: .top, endPoint: .bottom)))
                    }
                }
                ProgressBar(value: model.game.progress)
                    .frame(height: 12)
            }
            Spacer(minLength: 4)
            Pill(icon: CoinIcon(size: 20), text: "\(profile.coins)") { shop = true }
        }
        .padding(.horizontal, 8).padding(.vertical, 6)
        .background(RoundedRectangle(cornerRadius: 22, style: .continuous).fill(Theme.cream.opacity(0.88)))
        .softShadow(8, y: 4, opacity: 0.18)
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
        .frame(height: 100)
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
                            VStack(spacing: 0) {
                                UIIcon(name: "lock", size: 20)
                                HStack(spacing: 1) {
                                    CoinIcon(size: 11)
                                    Text("\(Economy.traySlotPrice)").font(Theme.font(11)).foregroundStyle(Theme.ink)
                                }
                            }
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                            .background(Inset(radius: 10, color: Theme.wood.mix(.black, 0.12)))
                        }
                        .buttonStyle(.plain)
                        .disabled(!model.canBuyTraySlot || i != model.game.trayCapacity)
                        .opacity(i == model.game.trayCapacity ? 1 : 0.55)
                    }
                }
                .aspectRatio(1, contentMode: .fit)
                .reportFrame { model.trayFrames[i] = $0 }
            }
        }
        .padding(8)
        .background(WoodShelf())
        .modifier(Shake(amount: CGFloat(model.trayShake)))
        .animation(.linear(duration: 0.4), value: model.trayShake)
    }

    // MARK: - 방

    /// 확대 배율 (1 = 화면 높이를 꽉 채움)과 옮긴 거리
    @State private var zoom: CGFloat = 1
    @State private var pan: CGSize = .zero
    @State private var zoomStart: CGFloat?
    @State private var panStart: CGSize?

    private var roomCanvas: some View {
        GeometryReader { geo in
            let W = geo.size.width, H = geo.size.height
            let fill = max(W / Room.width, H / Room.height)
            let minZoom = min(W / Room.width, H / Room.height) / fill
            let s = fill * zoom
            let cw = Room.width * s, ch = Room.height * s
            // 위·아래 화면 부품에 가린 곳도 볼 수 있게 조금 더 옮길 수 있다
            let slackTop: CGFloat = 170, slackBottom: CGFloat = 110
            let maxX = max(0, (cw - W) / 2)
            let maxY = max(0, (ch - H) / 2)
            let clamp: (CGSize) -> CGSize = { o in
                CGSize(width: min(maxX, max(-maxX, o.width)),
                       height: min(maxY + slackTop, max(-maxY - slackBottom, o.height)))
            }
            let off = clamp(pan)
            let origin = CGPoint(x: (W - cw) / 2 + off.width, y: (H - ch) / 2 + off.height)
            ZStack(alignment: .topLeading) {
                RoomView(room: profile.room, styles: profile.data.decor[profile.room.id] ?? [:])
                    .frame(width: cw, height: ch)
                ItemsLayer(model: model, scale: s)
                    .frame(width: cw, height: ch)
                if model.phase == .won { Sparkles().frame(width: cw, height: ch).allowsHitTesting(false) }
            }
            .frame(width: cw, height: ch)
            .reportFrame { model.roomFrame = $0 }
            .position(x: origin.x + cw / 2, y: origin.y + ch / 2)
            .frame(width: W, height: H)
            .contentShape(Rectangle())
            .gesture(
                SpatialTapGesture().onEnded { value in
                    model.tap(at: CGPoint(x: (value.location.x - origin.x) / s, y: (value.location.y - origin.y) / s))
                }
            )
            .simultaneousGesture(
                DragGesture(minimumDistance: 10)
                    .onChanged { v in
                        let start = panStart ?? clamp(pan)
                        if panStart == nil { panStart = start }
                        pan = CGSize(width: start.width + v.translation.width, height: start.height + v.translation.height)
                    }
                    .onEnded { _ in
                        panStart = nil
                        withAnimation(.spring(response: 0.3, dampingFraction: 0.85)) { pan = clamp(pan) }
                    }
            )
            .onChange(of: model.hintItem) { _, id in
                // 힌트(튜토리얼) 물건이 화면 밖이거나 위아래 부품에 가려 있으면 그쪽으로 옮긴다
                guard let id else { return }
                let c = ItemMasks.shared.center(of: model.level.items[id])
                let sx = origin.x + c.x * s, sy = origin.y + c.y * s
                let inside = sx > 50 && sx < W - 50 && sy > slackTop + 40 && sy < H - slackBottom - 40
                guard !inside else { return }
                let bandMid = (slackTop + H - slackBottom) / 2
                withAnimation(.spring(response: 0.5, dampingFraction: 0.85)) {
                    pan = clamp(CGSize(width: cw / 2 - c.x * s, height: ch / 2 - c.y * s + (bandMid - H / 2)))
                }
            }
            .simultaneousGesture(
                MagnifyGesture()
                    .onChanged { v in
                        let start = zoomStart ?? zoom
                        if zoomStart == nil { zoomStart = start }
                        zoom = min(2.2, max(minZoom * 0.9, start * v.magnification))
                    }
                    .onEnded { _ in
                        zoomStart = nil
                        withAnimation(.spring(response: 0.3, dampingFraction: 0.85)) {
                            zoom = min(2.2, max(minZoom, zoom))
                        }
                    }
            )
        }
        .ignoresSafeArea()
    }

    private var boosterButton: some View {
        Button { model.useHint() } label: {
            VStack(spacing: 0) {
                UIIcon(name: "hint", size: 30)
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
                .background(Capsule().fill(Theme.cream).overlay(Capsule().strokeBorder(.white, lineWidth: 1.5)))
                .softShadow(10, y: 5, opacity: 0.25)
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
                               dusty: model.game.dusty.contains(item.id),
                               pointing: model.hintItem == item.id && model.isTutorial)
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
    /// 튜토리얼: 손가락이 톡톡 누르는 시늉
    var pointing = false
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
            .background(alignment: .bottom) {
                // 바닥에 닿는 부드러운 그림자 (그림 바닥선 기준)
                Ellipse()
                    .fill(Theme.shade.opacity(0.45))
                    .frame(width: side * 0.62, height: side * 0.13)
                    .blur(radius: side * 0.05)
                    .offset(y: -side * (1 - f.anchor.y) + side * 0.03)
            }
            .background {
                if highlighted {
                    Circle()
                        .fill(RadialGradient(colors: [Color.white.opacity(0.95), Theme.butter.opacity(0.55), .clear],
                                             center: .center, startRadius: 0, endRadius: side * 0.62))
                        .scaleEffect(pulse ? 1.15 : 0.9)
                        .onAppear { withAnimation(.easeInOut(duration: 0.55).repeatForever()) { pulse = true } }
                }
            }
            .scaleEffect(highlighted && pulse ? 1.08 : 1, anchor: f.anchor)
            .rotationEffect(.degrees(item.rotation), anchor: f.anchor)
            .overlay {
                if pointing { TapHand(size: max(44, side * 0.55)).offset(x: side * 0.22, y: side * 0.18) }
            }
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
            ZStack(alignment: .bottom) {
                // 3D로 구운 열린 골판지 상자
                Image("ui_order_box").resizable().interpolation(.high).scaledToFit()
                    .softShadow(6, y: 4, opacity: 0.25)
                    .opacity(box == nil ? 0.45 : 1)
                    .scaleEffect(box?.closing == true ? 0.92 : 1, anchor: .bottom)
                if let box, let name {
                    // 상자 앞에 붙은 종이 이름표
                    VStack(spacing: 2) {
                        Text(name)
                            .font(Theme.font(15))
                            .foregroundStyle(Theme.ink)
                            .lineLimit(1).minimumScaleFactor(0.6)
                        HStack(spacing: 3) {
                            ForEach(0..<box.need, id: \.self) { i in
                                Capsule().fill(i < box.have ? Theme.mintDeep : Theme.shade.opacity(0.18))
                                    .frame(width: 10, height: 6)
                            }
                        }
                    }
                    .padding(.horizontal, 10).padding(.vertical, 5)
                    .background(RoundedRectangle(cornerRadius: 9, style: .continuous).fill(Theme.cream))
                    .rotationEffect(.degrees(-2))
                    .softShadow(3, y: 2, opacity: 0.3)
                    .padding(.bottom, 6)
                }
                if box?.closing == true {
                    Image(systemName: "checkmark.circle.fill")
                        .font(.system(size: 38, weight: .bold))
                        .symbolRenderingMode(.palette)
                        .foregroundStyle(.white, Theme.mintDeep)
                        .softShadow(4, y: 2, opacity: 0.35)
                        .padding(.bottom, 26)
                        .transition(.scale.combined(with: .opacity))
                    StarBurst().padding(.bottom, 30).allowsHitTesting(false)
                }
            }
            .padding(.top, 16)
            .scaleEffect(x: squash ? 1.08 : 1, y: squash ? 0.92 : 1, anchor: .bottom)

            if canFill, box?.closing != true {
                Button(action: onFill) {
                    HStack(spacing: 3) {
                        Text("채우기").font(Theme.font(12))
                        AdBadge()
                    }
                    .foregroundStyle(.white)
                    .padding(.horizontal, 9).padding(.vertical, 4)
                    .background(Capsule().fill(LinearGradient(colors: [Theme.butter, Theme.butterDeep], startPoint: .top, endPoint: .bottom)))
                    .softShadow(3, y: 2, opacity: 0.3)
                }
            }
        }
        .animation(.spring(response: 0.3, dampingFraction: 0.6), value: box?.closing)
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
            ZStack {
                Image("ui_order_box").resizable().interpolation(.high).scaledToFit()
                    .saturation(0.2).opacity(0.5)
                VStack(spacing: 4) {
                    UIIcon(name: "lock", size: 34)
                    HStack(spacing: 3) {
                        CoinIcon(size: 15)
                        Text("\(price)").font(Theme.font(14)).foregroundStyle(Theme.ink)
                    }
                    .padding(.horizontal, 8).padding(.vertical, 3)
                    .background(Capsule().fill(Theme.cream))
                    .softShadow(3, y: 2, opacity: 0.25)
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .padding(.top, 16)
        }
        .buttonStyle(.plain)
    }
}

struct TraySlot: View {
    let art: String?
    var body: some View {
        ZStack {
            Inset(radius: 10, color: Theme.wood.mix(.black, 0.12))
            if let art {
                Image(art).resizable().interpolation(.high).padding(3)
                    .softShadow(2, y: 2, opacity: 0.3)
                    .transition(.scale.combined(with: .opacity))
            }
        }
        .animation(.spring(response: 0.25, dampingFraction: 0.6), value: art)
    }
}

/// 보관함 바탕: 둥근 원목 선반
struct WoodShelf: View {
    var body: some View {
        let shape = RoundedRectangle(cornerRadius: 18, style: .continuous)
        shape.fill(LinearGradient(colors: [Theme.wood.mix(.white, 0.18), Theme.wood], startPoint: .top, endPoint: .bottom))
            .overlay(shape.strokeBorder(.white.opacity(0.35), lineWidth: 1.5))
            .background(shape.fill(Theme.wood.mix(.black, 0.25)).offset(y: 5))
            .softShadow(8, y: 8, opacity: 0.25)
    }
}

/// 화면 바탕: 따뜻한 빛이 위에서 내려오는 느낌
struct Backdrop: View {
    var body: some View {
        ZStack {
            LinearGradient(colors: [Color(hex: 0xFBE7D6), Color(hex: 0xF2CFB8)], startPoint: .top, endPoint: .bottom)
            RadialGradient(colors: [.white.opacity(0.55), .clear], center: .init(x: 0.5, y: 0.0), startRadius: 0, endRadius: 420)
        }
        .ignoresSafeArea()
    }
}

struct ProgressBar: View {
    let value: Double
    var body: some View {
        GeometryReader { g in
            ZStack(alignment: .leading) {
                Inset(radius: g.size.height / 2)
                Capsule()
                    .fill(LinearGradient(colors: [Theme.mint.mix(.white, 0.25), Theme.mintDeep], startPoint: .top, endPoint: .bottom))
                    .overlay(alignment: .top) { Capsule().fill(.white.opacity(0.35)).frame(height: g.size.height * 0.3).padding(.horizontal, 4).padding(.top, 2) }
                    .frame(width: max(g.size.height, g.size.width * value))
                    .animation(.spring(response: 0.4), value: value)
            }
        }
    }
}

/// 포물선으로 날아가 작아지며 상자/보관함에 쏙
/// 상자가 닫힐 때 별이 사방으로 튀는 연출
struct StarBurst: View {
    @State private var go = false
    var body: some View {
        ZStack {
            ForEach(0..<8, id: \.self) { i in
                let a = Double(i) / 8 * 2 * .pi + 0.3
                StarIcon(size: i % 2 == 0 ? 18 : 12)
                    .offset(x: go ? cos(a) * 58 : 0, y: go ? sin(a) * 46 : 0)
                    .scaleEffect(go ? 0.6 : 1.1)
                    .opacity(go ? 0 : 1)
            }
        }
        .onAppear { withAnimation(.easeOut(duration: 0.6)) { go = true } }
    }
}

/// 튜토리얼 손가락: 물건을 톡톡 누르는 시늉
struct TapHand: View {
    let size: CGFloat
    @State private var down = false
    var body: some View {
        ZStack {
            Image(systemName: "hand.point.up.left.fill")
                .font(.system(size: size, weight: .black))
                .foregroundStyle(Theme.line)
                .offset(x: 1.5, y: 2)
            Image(systemName: "hand.point.up.left.fill")
                .font(.system(size: size * 0.92, weight: .black))
                .foregroundStyle(.white)
        }
        .rotationEffect(.degrees(-12))
        .scaleEffect(down ? 0.86 : 1, anchor: .topLeading)
        .offset(x: down ? -4 : 6, y: down ? -4 : 8)
        .softShadow(4, y: 3, opacity: 0.3)
        .onAppear { withAnimation(.easeInOut(duration: 0.55).repeatForever()) { down = true } }
        .allowsHitTesting(false)
    }
}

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
