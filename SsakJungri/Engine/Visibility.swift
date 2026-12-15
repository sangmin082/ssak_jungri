import Foundation

/// 물건이 얼마나 보이는가 (위에 놓인 물건에 가려지지 않은 비율). 그림 대신 타원으로 근사한다.
enum Visibility {
    /// 타원 안의 표본 점 (단위 원 좌표)
    static let samples: [(Double, Double)] = {
        var pts: [(Double, Double)] = []
        let n = 6
        for i in 0..<n {
            for j in 0..<n {
                let u = (Double(i) + 0.5) / Double(n) * 2 - 1
                let v = (Double(j) + 0.5) / Double(n) * 2 - 1
                if u * u + v * v <= 1 { pts.append((u, v)) }
            }
        }
        return pts
    }()

    /// `items` 중 `present`에 든 것만 남아 있다고 보고, index번 물건이 보이는 비율
    static func visibleFraction(of index: Int, items: [PlacedItem], present: [Bool]) -> Double {
        let it = items[index]
        let above = (index + 1 < items.count) ? (index + 1..<items.count).filter { present[$0] && overlaps(items[$0], it) } : []
        if above.isEmpty { return 1 }
        var visible = 0
        for (u, v) in samples {
            let px = it.cx + u * it.rx, py = it.cy + v * it.ry
            if !above.contains(where: { items[$0].ellipseContains(px, py) }) { visible += 1 }
        }
        return Double(visible) / Double(samples.count)
    }

    static func overlaps(_ a: PlacedItem, _ b: PlacedItem) -> Bool {
        abs(a.cx - b.cx) < a.rx + b.rx && abs(a.cy - b.cy) < a.ry + b.ry
    }

    /// 누를 수 있다고 보는 물건 (보이는 비율이 threshold 이상)
    static func accessible(items: [PlacedItem], present: [Bool], threshold: Double = 0.2) -> [Int] {
        items.indices.filter { present[$0] && visibleFraction(of: $0, items: items, present: present) >= threshold }
    }
}
