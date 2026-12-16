import SwiftUI

/// 상자 칸에 보이는 상태 (엔진보다 조금 늦게, 날아가는 연출에 맞춰 바뀐다)
struct BoxUI: Identifiable, Equatable {
    let id = UUID()
    let category: String
    let need: Int
    var have: Int
    var closing = false
    var bounce = 0
}

/// 날아가는 물건
struct Flyer: Identifiable {
    let id = UUID()
    let art: String
    let from: CGPoint
    let to: CGPoint
    let fromSize: CGFloat
    let toSize: CGFloat
    let rotation: Double
    let duration: Double
}

/// 먼지 털기 연출
struct Puff: Identifiable, Equatable {
    let id = UUID()
    let at: CGPoint
    let size: CGFloat
}

struct ComboPop: Identifiable, Equatable {
    let id = UUID()
    let combo: Int
    let at: CGPoint
}

@MainActor
final class PlayModel: ObservableObject {
    enum Phase: Equatable { case playing, failed, won, result }

    let level: Level
    @Published private(set) var game: GameState
    @Published private(set) var boxes: [BoxUI?]
    @Published private(set) var tray: [Int] = []
    @Published private(set) var flyers: [Flyer] = []
    @Published private(set) var phase: Phase = .playing
    @Published private(set) var hintItem: Int?
    @Published private(set) var combo: ComboPop?
    @Published private(set) var trayShake = 0
    @Published private(set) var toast: String?
    @Published private(set) var freeHints = 0
    @Published private(set) var fillsUsed = 0
    @Published private(set) var adContinueUsed = false
    /// 결과
    @Published private(set) var earnedStars = 0
    @Published private(set) var earnedCoins = 0
    @Published private(set) var chest = false
    @Published private(set) var doubled = false
    @Published private(set) var puffs: [Puff] = []
    @Published private(set) var newCollected = 0
    @Published private(set) var weeklyBonus = false

    static let maxFills = 2
    private let flight = 0.42

    // 화면 좌표 ("play" 좌표계) — 뷰가 알려 준다
    var boxFrames: [Int: CGRect] = [:]
    var trayFrames: [Int: CGRect] = [:]
    var roomFrame: CGRect = .zero
    var roomScale: CGFloat { roomFrame.width / Room.width }

    private var slotFree: [Int: Date] = [:]
    private var trayLand: [Int: Date] = [:]
    private var trayIncoming = 0
    private var pending = 0
    private var lastBoxTap = Date.distantPast
    private var comboCount = 0
    private var comboCoins = 0
    private(set) var tapped = false

    init(level: Level, streakTier: Int) {
        self.level = level
        var game = GameState(level: level)
        let streakTier = level.daily == nil ? streakTier : 0
        if streakTier >= 2 { game.addTraySlot() }
        if streakTier >= 3 { _ = game.unlockThirdBox() }
        self.game = game
        boxes = game.boxes.map { $0.map { BoxUI(category: $0.category, need: $0.need, have: $0.have) } }
        freeHints = streakTier >= 1 ? 1 : 0
        if streakTier > 0 { toast = "연승 보너스!" }
        tutorialToast()
        if level.number == 1 {
            // 화면이 자리 잡은 뒤에 (힌트 물건 쪽으로 화면을 옮길 수 있게)
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.showTutorialHint() }
        }
    }

    var isDaily: Bool { level.daily != nil }
    var isTutorial: Bool { !isDaily && level.number <= 3 }
    var title: String { isDaily ? "오늘의 정리" : "레벨 \(level.number)" }
    /// 포기하면 하트가 주는가
    var costsHeart: Bool { !isDaily && Profile.shared.heartsMatter(level: level.number) && !Profile.shared.heartsUnlimited }
    var categoryName: (String) -> String = { Catalog.category($0)?.name ?? $0 }

    // MARK: - 누르기

    /// 방 단위의 점을 누름
    func tap(at p: CGPoint) {
        guard phase == .playing else { return }
        let masks = ItemMasks.shared
        guard let id = game.level.items.indices.reversed().first(where: {
            game.canTap($0) && masks.contains(level.items[$0], p, cover: game.dusty.contains($0) ? "item_dust_1" : nil)
        }) else { return }
        tapItem(id)
    }

    func tapItem(_ id: Int) {
        guard phase == .playing else { return }
        tapped = true
        if hintItem == id || hintItem.map({ !game.present[$0] }) == true { hintItem = nil }
        let events = game.tap(id)
        guard !events.isEmpty else { return }
        if case .dustWiped = events.first {
            let item = level.items[id]
            puffs.append(Puff(at: screenPoint(ItemMasks.shared.center(of: item)), size: item.size * roomScale * 1.3))
            Sound.play("tray", volume: 0.6)
            Haptics.soft()
            return
        }
        if case .parcelOpened = events.first {
            Sound.play("box")
            Haptics.place()
            let item = level.items[id]
            puffs.append(Puff(at: screenPoint(ItemMasks.shared.center(of: item)), size: item.size * roomScale * 1.6))
            play(Array(events.dropFirst()))
            return
        }
        if case .failed = events.first {
            Sound.play("fail")
            Haptics.failure()
            trayShake += 1
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.45) { [weak self] in self?.phase = .failed }
            return
        }
        // 콤보: 상자로 바로 간 것만
        if events.contains(where: { if case .toBox = $0 { return true } else { return false } }) {
            comboCount = Date().timeIntervalSince(lastBoxTap) < 1.8 ? comboCount + 1 : 1
            lastBoxTap = Date()
            if comboCount >= Economy.comboBonusFrom { comboCoins += Economy.comboBonus }
            if comboCount >= 2 { combo = ComboPop(combo: comboCount, at: screenPoint(ItemMasks.shared.center(of: level.items[id]))) }
            Haptics.place()
        } else {
            comboCount = 0
            Haptics.soft()
        }
        if level.number == 1 && hintItem == nil { DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { [weak self] in self?.showTutorialHint() } }
        play(events)
    }

    // MARK: - 연출 순서

    private func play(_ events: [GameEvent]) {
        let now = Date()
        var winAt = now
        for event in events {
            switch event {
            case let .toBox(item, slot):
                let launch = max(now, (slotFree[slot] ?? now).addingTimeInterval(-flight))
                let land = launch.addingTimeInterval(flight)
                let from = screenPoint(ItemMasks.shared.center(of: level.items[item]))
                let size = level.items[item].size * roomScale
                let rot = level.items[item].rotation
                schedule(launch) { [weak self] in self?.fly(item, from: from, fromSize: size, rotation: rot, toSlot: slot) }
                let c = comboCount
                let art = level.items[item].art
                schedule(land) { [weak self] in self?.landInBox(slot, combo: c, art: art) }
                slotFree[slot] = land
                winAt = max(winAt, land)
            case let .toTray(item):
                let index = tray.count + trayIncoming
                trayIncoming += 1
                let land = now.addingTimeInterval(flight)
                trayLand[item] = land
                let from = screenPoint(ItemMasks.shared.center(of: level.items[item]))
                let target = trayFrames[index].map { CGPoint(x: $0.midX, y: $0.midY) } ?? from
                let toSize = (trayFrames[index]?.width ?? 40) * 0.82
                flyers.append(Flyer(art: level.items[item].art, from: from, to: target, fromSize: level.items[item].size * roomScale,
                                    toSize: toSize, rotation: level.items[item].rotation, duration: flight))
                schedule(land) { [weak self] in
                    guard let self else { return }
                    self.trayIncoming -= 1
                    self.tray.append(item)
                    Sound.play("tray")
                }
                winAt = max(winAt, land)
            case let .trayToBox(item, slot):
                let launch = max(now, slotFree[slot] ?? now, trayLand[item] ?? now)
                let land = launch.addingTimeInterval(flight)
                schedule(launch) { [weak self] in
                    guard let self else { return }
                    let index = self.tray.firstIndex(of: item) ?? 0
                    let from = self.trayFrames[index].map { CGPoint(x: $0.midX, y: $0.midY) } ?? .zero
                    let size = (self.trayFrames[index]?.width ?? 40) * 0.82
                    self.tray.removeAll { $0 == item }
                    self.fly(item, from: from, fromSize: size, rotation: 0, toSlot: slot)
                }
                let art = level.items[item].art
                schedule(land) { [weak self] in self?.landInBox(slot, combo: 1, art: art) }
                slotFree[slot] = land
                winAt = max(winAt, land)
            case let .boxCompleted(slot, _):
                let at = (slotFree[slot] ?? now).addingTimeInterval(0.08)
                schedule(at) { [weak self] in
                    guard let self, self.boxes[slot] != nil else { return }
                    self.boxes[slot]?.closing = true
                    Sound.play("box")
                    Haptics.success()
                }
                schedule(at.addingTimeInterval(0.5)) { [weak self] in
                    withAnimation(.easeIn(duration: 0.2)) { self?.boxes[slot] = nil }
                }
                slotFree[slot] = at.addingTimeInterval(0.55)
                winAt = max(winAt, at.addingTimeInterval(0.55))
            case let .boxOpened(slot, category):
                let at = slotFree[slot] ?? now
                let need = level.spec.boxSize
                schedule(at) { [weak self] in
                    withAnimation(.spring(response: 0.35, dampingFraction: 0.6)) {
                        self?.boxes[slot] = BoxUI(category: category, need: need, have: 0)
                    }
                }
                slotFree[slot] = at.addingTimeInterval(0.3)
            case .won:
                schedule(winAt.addingTimeInterval(0.3)) { [weak self] in self?.win() }
            case .failed, .dustWiped, .parcelOpened:
                break
            }
        }
    }

    private func fly(_ item: Int, from: CGPoint, fromSize: CGFloat, rotation: Double, toSlot slot: Int) {
        let frame = boxFrames[slot] ?? .zero
        flyers.append(Flyer(art: level.items[item].art, from: from, to: CGPoint(x: frame.midX, y: frame.midY + frame.height * 0.05),
                            fromSize: fromSize, toSize: min(frame.width, frame.height) * 0.5, rotation: rotation, duration: flight))
    }

    private func landInBox(_ slot: Int, combo: Int, art: String) {
        if Profile.shared.collect(art) { newCollected += 1 }
        guard boxes[slot] != nil else { return }
        boxes[slot]!.have = min(boxes[slot]!.need, boxes[slot]!.have + 1)
        boxes[slot]!.bounce += 1
        Sound.pop(combo: combo)
    }

    func flyerDone(_ id: UUID) { flyers.removeAll { $0.id == id } }
    func puffDone(_ id: UUID) { puffs.removeAll { $0.id == id } }

    private func schedule(_ at: Date, _ action: @escaping () -> Void) {
        pending += 1
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0, at.timeIntervalSinceNow)) { [weak self] in
            action()
            guard let self else { return }
            self.pending -= 1
            if self.pending == 0 { self.reconcile() }
        }
    }

    /// 연출이 다 끝나면 화면을 엔진 상태에 정확히 맞춘다
    private func reconcile() {
        tray = game.tray
        trayIncoming = 0
        for slot in 0..<GameState.boxSlots {
            if let box = game.boxes[slot] {
                if boxes[slot]?.category != box.category || boxes[slot]?.closing == true {
                    boxes[slot] = BoxUI(category: box.category, need: box.need, have: box.have)
                } else {
                    boxes[slot]?.have = box.have
                }
            } else if boxes[slot] != nil {
                boxes[slot] = nil
            }
        }
    }

    func screenPoint(_ roomPoint: CGPoint) -> CGPoint {
        CGPoint(x: roomFrame.minX + roomPoint.x * roomScale, y: roomFrame.minY + roomPoint.y * roomScale)
    }

    // MARK: - 도구와 구매

    var canBuyTraySlot: Bool { game.trayCapacity < GameState.maxTray && phase == .playing }

    func buyTraySlot() {
        guard canBuyTraySlot, Profile.shared.spend(Economy.traySlotPrice) else { return }
        game.addTraySlot()
        Sound.play("coin")
    }

    func buyThirdBox() {
        guard !game.thirdBoxUnlocked, phase == .playing, Profile.shared.spend(Economy.thirdBoxPrice) else { return }
        Sound.play("coin")
        play(game.unlockThirdBox())
    }

    func useHint() {
        guard phase == .playing else { return }
        if freeHints > 0 {
            guard let id = game.hint(counting: false) else { return }
            freeHints -= 1
            hintItem = id
        } else {
            guard Profile.shared.coins >= Economy.hintPrice, let id = game.hint() else { return }
            _ = Profile.shared.spend(Economy.hintPrice)
            hintItem = id
        }
        Sound.play("coin")
        let id = hintItem
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) { [weak self] in
            if self?.hintItem == id { self?.hintItem = nil }
        }
    }

    var canFill: Bool { fillsUsed < PlayModel.maxFills && phase == .playing }

    /// 채우기 (보상형 광고)
    func fill(slot: Int) {
        guard canFill, game.boxes[slot] != nil else { return }
        AdManager.shared.showRewarded { [weak self] in
            guard let self, self.phase == .playing, self.game.boxes[slot] != nil else { return }
            self.fillsUsed += 1
            self.tapped = true
            self.play(self.game.fill(slot: slot))
        }
    }

    // MARK: - 실패와 이어하기

    var boxesLeft: Int {
        game.boxes.compactMap { $0 }.count + game.boxesLeft.values.reduce(0, +)
    }

    func continueWithAd() {
        guard phase == .failed, !adContinueUsed else { return }
        AdManager.shared.showRewarded { [weak self] in
            guard let self else { return }
            self.adContinueUsed = true
            _ = withAnimation(.spring(response: 0.4, dampingFraction: 0.7)) { self.game.returnTrayItems(3) }
            self.reconcile()
            self.phase = .playing
        }
    }

    func continueWithCoins() {
        guard phase == .failed, game.trayCapacity < GameState.maxTray, Profile.shared.spend(Economy.continueSlotPrice) else { return }
        Sound.play("coin")
        game.addTraySlot()
        phase = .playing
    }

    var canContinueWithCoins: Bool { game.trayCapacity < GameState.maxTray }

    // MARK: - 클리어

    private func win() {
        guard phase == .playing else { return }
        phase = .won
        hintItem = nil
        Sound.play("win")
        Haptics.success()
        let profile = Profile.shared
        if let day = level.daily {
            let result = profile.winDaily(day: day)
            earnedStars = 1
            earnedCoins = result.coins + comboCoins
            weeklyBonus = result.weekly
            if comboCoins > 0 { profile.addCoins(comboCoins) }
        } else {
            earnedStars = Economy.stars(continues: game.continues, boosters: game.boostersUsed)
            earnedCoins = Economy.reward(level: level, stars: earnedStars, combos: comboCoins)
            chest = level.number % 10 == 0
            profile.winLevel(stars: earnedStars, coins: earnedCoins + (chest ? 100 : 0))
            if chest { profile.grantUnlimitedHearts(minutes: 30) }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.7) { [weak self] in
            withAnimation(.spring(response: 0.45, dampingFraction: 0.75)) { self?.phase = .result }
        }
    }

    func doubleCoins() {
        guard phase == .result, !doubled else { return }
        AdManager.shared.showRewarded { [weak self] in
            guard let self, !self.doubled else { return }
            self.doubled = true
            Profile.shared.addCoins(self.earnedCoins)
            Sound.play("coin")
        }
    }

    // MARK: - 튜토리얼

    private func tutorialToast() {
        if isDaily {
            toast = "오늘의 정리! 하트 걱정 없이 즐겨요"
        } else {
        switch level.number {
        case 1: toast = "상자에 적힌 물건을 찾아 톡 눌러요!"
        case 2: toast = "맞는 상자가 없으면 보관함에 들어가요"
        case 3: toast = "보관함이 꽉 찬 채 잘못 누르면 실패!"
        case 16: toast = "먼지 덮인 물건은 한 번 눌러 털어요!"
        case Economy.freeHeartLevels + 1: toast = "이제부터는 포기하면 하트가 줄어요"
        case 26: toast = "택배 상자를 열면 물건이 쏟아져요"
        default: if level.spec.isHard { toast = "어려운 레벨! 보상 2배" }
        }
        }
        let t = toast
        DispatchQueue.main.asyncAfter(deadline: .now() + 3.2) { [weak self] in
            if self?.toast == t { withAnimation { self?.toast = nil } }
        }
    }

    private func showTutorialHint() {
        guard phase == .playing, level.number == 1 else { return }
        let active = game.activeCategories
        hintItem = game.present.indices.last { game.canTap($0) && active.contains(level.items[$0].category) }
    }
}
