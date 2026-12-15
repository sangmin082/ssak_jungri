import Foundation

/// 레벨 번호 → 배치. 씨앗이 레벨 번호로 정해지므로 같은 레벨은 언제나 같다. 레벨은 끝없이 만들 수 있다.
public enum Generator {
    public static let maxItems = 72

    public static func level(_ number: Int, room: Room = Rooms.living) -> Level {
        let spec = LevelSpec.forLevel(number)
        let base = UInt64(truncatingIfNeeded: number) &* 0x9E37_79B9_7F4A_7C15 ^ 0x5EED_C0DE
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
            if total + n * spec.boxSize > maxItems { n = 1 }
            if total + n * spec.boxSize > maxItems { break }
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
            let size = c.size * surface.scale * rng.range(0.92, 1.08)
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
        // 뒤(위쪽) → 앞(아래쪽)
        placed.sort { $0.y < $1.y }
        let items = placed.enumerated().map { i, p in
            PlacedItem(id: i, category: p.c.id, art: p.c.art(p.v), x: p.x, y: p.y, size: p.size, rotation: p.rot, z: i)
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
            let accessible = Visibility.accessible(items: level.items, present: game.present)
            let active = game.activeCategories
            if let id = accessible.last(where: { active.contains(level.items[$0].category) }) {
                _ = game.tap(id)
                continue
            }
            // 맞는 게 안 보이면: 보관 칸에 이미 있는 종류 → 많이 보이는 종류 순으로 담는다
            let inTray = Dictionary(grouping: game.tray, by: { level.items[$0].category }).mapValues(\.count)
            let visibleCount = Dictionary(grouping: accessible, by: { level.items[$0].category }).mapValues(\.count)
            guard let id = accessible.max(by: { a, b in
                let ca = level.items[a].category, cb = level.items[b].category
                let ka = (inTray[ca] ?? 0) * 10 + (visibleCount[ca] ?? 0)
                let kb = (inTray[cb] ?? 0) * 10 + (visibleCount[cb] ?? 0)
                return ka != kb ? ka < kb : a < b
            }) else { return nil }
            _ = game.tap(id)
            peak = max(peak, game.tray.count)
        }
        return game.status == .won ? peak : nil
    }
}
