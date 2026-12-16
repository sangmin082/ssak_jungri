import Foundation

/// 레벨 번호 → 배치. 씨앗이 레벨 번호로 정해지므로 같은 레벨은 언제나 같다. 레벨은 끝없이 만들 수 있다.
public enum Generator {
    public static let maxItems = 60
    /// 물건 크기 배율 (3D 그림은 여백이 있어 작아 보여서 키운다)
    public static let itemScale = 1.4

    public static func level(_ number: Int, room: Room = Rooms.living) -> Level {
        level(number, room: room, spec: LevelSpec.forLevel(number),
              seed: UInt64(truncatingIfNeeded: number) &* 0x9E37_79B9_7F4A_7C15 ^ 0x5EED_C0DE ^ room.seedSalt)
    }

    public static func level(_ number: Int, room: Room, spec: LevelSpec, seed base: UInt64) -> Level {
        var fallback: Level?
        for attempt in 0..<40 {
            var rng = SplitMix64(seed: base &+ UInt64(attempt))
            // 여러 번 실패하면 덜 겹치게
            var s = spec
            if attempt >= 20 { s.clutter = max(0, s.clutter - 0.3) }
            let draft = make(number: number, spec: s, room: room, rng: &rng)
            let margin = spec.isHard || number <= 3 ? 0 : 1
            if let peak = Solver.solve(draft), peak <= spec.trayCapacity - margin {
                return Level(number: number, room: room.id, spec: spec, items: draft.items, categoryOrder: draft.categoryOrder,
                             boxesPerCategory: draft.boxesPerCategory, solverTrayPeak: peak)
            }
            if fallback == nil, let peak = Solver.solve(draft) {
                fallback = Level(number: number, room: room.id, spec: spec, items: draft.items, categoryOrder: draft.categoryOrder,
                                 boxesPerCategory: draft.boxesPerCategory, solverTrayPeak: peak)
            }
        }
        if let fallback { return fallback }
        // 마지막 수단: 하나도 겹치지 않게
        var rng = SplitMix64(seed: base)
        var s = spec
        s.clutter = 0
        let draft = make(number: number, spec: s, room: room, rng: &rng)
        return Level(number: number, room: room.id, spec: spec, items: draft.items, categoryOrder: draft.categoryOrder,
                     boxesPerCategory: draft.boxesPerCategory, solverTrayPeak: Solver.solve(draft) ?? spec.trayCapacity)
    }

    static func make(number: Int, spec: LevelSpec, room: Room, rng: inout SplitMix64) -> Level {
        // 종류 고르기 (첫 레벨은 알아보기 쉬운 것으로)
        var pool = Catalog.all
        pool.shuffle(using: &rng)
        if number == 1 {
            pool = ["fruit", "toy"].compactMap(Catalog.category) + pool.filter { !["fruit", "toy"].contains($0.id) }
        }
        let picked = Array(pool.prefix(spec.categoryCount))

        var boxes: [String: Int] = [:]
        var total = 0
        var used: [Category] = []
        for c in picked {
            var n = Int(rng.range(Double(spec.boxesPerCategory.lowerBound), Double(spec.boxesPerCategory.upperBound) + 0.999))
            let budget = maxItems - spec.parcels   // 택배 상자도 한 칸씩 차지한다
            if total + n * spec.boxSize > budget { n = 1 }
            if total + n * spec.boxSize > budget { break }
            boxes[c.id] = n
            total += n * spec.boxSize
            used.append(c)
        }
        let categories = used

        // 물건 목록 (같은 종류 안에서 생김새가 고루 나오게)
        var drafts: [(Category, Int)] = []
        for c in categories {
            var variants = Array(1...c.variants)
            variants.shuffle(using: &rng)
            for k in 0..<(boxes[c.id]! * spec.boxSize) {
                drafts.append((c, variants[k % variants.count]))
            }
        }
        drafts.shuffle(using: &rng)

        // 배치
        let weightSum = room.surfaces.reduce(0) { $0 + $1.weight }
        var placed: [(x: Double, y: Double, size: Double, rot: Double, c: Category, v: Int)] = []
        for (c, v) in drafts {
            var pick = rng.unit() * weightSum
            var surface = room.surfaces[0]
            for s in room.surfaces {
                pick -= s.weight
                if pick <= 0 { surface = s; break }
            }
            let size = c.size * itemScale * surface.scale * rng.range(0.92, 1.08)
            let rot = rng.unit() < 0.6 ? rng.range(-14, 14) : 0
            var best = (x: 0.0, y: 0.0, score: Double.infinity)
            let pile = rng.unit() < spec.clutter
            let tries = pile ? 1 : 6
            for _ in 0..<tries {
                let x = rng.range(surface.x0 + size * 0.3, max(surface.x0 + size * 0.3, surface.x1 - size * 0.3))
                let y = rng.range(surface.y0, surface.y1)
                var score = 0.0
                for p in placed {
                    let dx = abs(p.x - x), dy = abs(p.y - y)
                    let lim = (p.size + size) * 0.42
                    if dx < lim && dy < lim { score += (lim - dx) * (lim - dy) }
                }
                if score < best.score { best = (x, y, score) }
            }
            placed.append((best.x, best.y, size, rot, c, v))
        }
        // 택배 상자: 바닥에 놓고, 물건 몇 개를 그 둘레로 옮겨 상자 안에 넣는다
        var parcelOf: [Int: Int] = [:]          // placed 위치 → 상자 번호
        var parcels: [(x: Double, y: Double, size: Double)] = []
        let floors = room.surfaces.filter { $0.scale >= 1.0 && $0.y1 - $0.y0 > 60 }
        if spec.parcels > 0, !floors.isEmpty, placed.count > spec.parcels * 6 {
            var free = Array(placed.indices)
            free.shuffle(using: &rng)
            for k in 0..<spec.parcels {
                let f = floors[Int(rng.unit() * Double(floors.count)) % floors.count]
                let size = 150.0 * itemScale * 0.9
                let px = rng.range(f.x0 + 80, max(f.x0 + 80, f.x1 - 80)), py = rng.range(f.y0 + 20, f.y1)
                parcels.append((px, py, size))
                let count = 3 + Int(rng.unit() * 2)
                for _ in 0..<count where !free.isEmpty {
                    let i = free.removeLast()
                    let a = rng.range(0, 2 * .pi), r = rng.range(70, 130)
                    placed[i].x = min(Room.width - 40, max(40, px + cos(a) * r))
                    placed[i].y = min(f.y1, max(f.y0, py + sin(a) * r * 0.35))
                    parcelOf[i] = k
                }
            }
        }
        // 뒤(위쪽) → 앞(아래쪽). 택배 상자는 마지막에 끼워 넣는다
        var entries: [(p: (x: Double, y: Double, size: Double, rot: Double, c: Category, v: Int)?, parcel: Int?, inside: Int?, y: Double)] =
            placed.indices.map { (placed[$0], nil, parcelOf[$0], placed[$0].y) }
        for (k, b) in parcels.enumerated() { entries.append((nil, k, nil, b.y + 0.5)) }
        entries.sort { $0.y < $1.y }
        var parcelID: [Int: Int] = [:]
        for (i, e) in entries.enumerated() { if let k = e.parcel { parcelID[k] = i } }
        var dustBudget = Int((Double(placed.count) * spec.dust).rounded())
        let items: [PlacedItem] = entries.enumerated().map { i, e in
            if let k = e.parcel {
                let b = parcels[k]
                return PlacedItem(id: i, category: PlacedItem.parcel, art: "item_parcel_1", x: b.x, y: b.y, size: b.size, rotation: 0, z: i)
            }
            let p = e.p!
            var item = PlacedItem(id: i, category: p.c.id, art: p.c.art(p.v), x: p.x, y: p.y, size: p.size, rotation: p.rot, z: i)
            item.inside = e.inside.flatMap { parcelID[$0] }
            if dustBudget > 0, item.inside == nil, rng.unit() < spec.dust * 2.5 {
                item.dusty = true
                dustBudget -= 1
            }
            return item
        }
        var order = categories.map(\.id)
        order.shuffle(using: &rng)
        return Level(number: number, room: room.id, spec: spec, items: items, categoryOrder: order,
                     boxesPerCategory: boxes, solverTrayPeak: 0)
    }
}

/// 욕심쟁이 풀이기: 보이는 물건만 눌러서 깰 수 있는지, 보관 칸이 최대 몇 개 차는지
public enum Solver {
    public static func solve(_ level: Level) -> Int? {
        var game = GameState(level: level)
        var peak = 0
        var guardCount = 0
        while game.status == .playing {
            guardCount += 1
            if guardCount > level.items.count * 3 { return nil }
            let accessible = Visibility.accessible(items: level.items, present: game.visible)
            let active = game.activeCategories
            if let id = accessible.last(where: { active.contains(level.items[$0].category) }) {
                _ = game.tap(id)
                if game.canTap(id) { _ = game.tap(id) }  // 먼지였으면 한 번 더
                continue
            }
            // 맞는 게 안 보이면 택배 상자부터 연다
            if let parcel = accessible.last(where: { level.items[$0].isParcel }) {
                _ = game.tap(parcel)
                continue
            }
            // 맞는 게 안 보이면: 보관 칸에 이미 있는 종류 → 많이 보이는 종류 순으로 담는다
            let inTray = Dictionary(grouping: game.tray, by: { level.items[$0].category }).mapValues(\.count)
            let visibleCount = Dictionary(grouping: accessible, by: { level.items[$0].category }).mapValues(\.count)
            guard let id = accessible.filter({ !level.items[$0].isParcel }).max(by: { a, b in
                let ca = level.items[a].category, cb = level.items[b].category
                let ka = (inTray[ca] ?? 0) * 10 + (visibleCount[ca] ?? 0)
                let kb = (inTray[cb] ?? 0) * 10 + (visibleCount[cb] ?? 0)
                return ka != kb ? ka < kb : a < b
            }) else { return nil }
            _ = game.tap(id)
            if game.canTap(id) { _ = game.tap(id) }  // 먼지였으면 한 번 더
            peak = max(peak, game.tray.count)
        }
        return game.status == .won ? peak : nil
    }
}
