import Foundation

/// 방에 놓인 물건 하나
public struct PlacedItem: Identifiable, Hashable, Sendable {
    public let id: Int
    public let category: String
    public let art: String
    /// 바닥 가운데 점 (방 단위)
    public let x: Double
    public let y: Double
    /// 그림 한 변의 길이 (방 단위)
    public let size: Double
    /// 기울기 (도)
    public let rotation: Double
    /// 클수록 앞 (= 배열 순서)
    public let z: Int
    /// 먼지에 덮여 있다: 처음 누르면 먼지만 털린다
    public var dusty: Bool = false
    /// 이 id의 택배 상자 안에 들어 있다 (상자를 열 때까지 보이지 않는다)
    public var inside: Int? = nil

    public var isParcel: Bool { category == PlacedItem.parcel }
    public static let parcel = "parcel"

    /// 가려짐 계산에 쓰는 타원 (그림의 몸통 근사)
    var cx: Double { x }
    var cy: Double { y - size * 0.45 }
    var rx: Double { size * 0.40 }
    var ry: Double { size * 0.42 }

    func ellipseContains(_ px: Double, _ py: Double) -> Bool {
        let dx = (px - cx) / rx, dy = (py - cy) / ry
        return dx * dx + dy * dy <= 1
    }
}

/// 레벨의 규칙 값
public struct LevelSpec: Equatable, Sendable {
    public var categoryCount: Int
    public var boxSize: Int
    /// 종류마다 상자 몇 개 분량인가
    public var boxesPerCategory: ClosedRange<Int>
    public var trayCapacity: Int
    public var isHard: Bool
    /// 물건끼리 얼마나 붙여 쌓는가 (0...1)
    public var clutter: Double
    /// 먼지 덮인 물건 비율 (0이면 없음)
    public var dust: Double = 0
    /// 택배 상자 수
    public var parcels: Int = 0

    public static func forLevel(_ n: Int) -> LevelSpec {
        let hard = n >= 10 && n % 5 == 0
        var spec: LevelSpec
        switch n {
        case ...1: spec = LevelSpec(categoryCount: 2, boxSize: 3, boxesPerCategory: 1...1, trayCapacity: 5, isHard: false, clutter: 0.0)
        case 2: spec = LevelSpec(categoryCount: 3, boxSize: 3, boxesPerCategory: 1...1, trayCapacity: 5, isHard: false, clutter: 0.1)
        case 3: spec = LevelSpec(categoryCount: 4, boxSize: 3, boxesPerCategory: 1...1, trayCapacity: 5, isHard: false, clutter: 0.2)
        case 4...6: spec = LevelSpec(categoryCount: 5, boxSize: 3, boxesPerCategory: 1...2, trayCapacity: 5, isHard: false, clutter: 0.3)
        case 7...12: spec = LevelSpec(categoryCount: 6, boxSize: 4, boxesPerCategory: 1...2, trayCapacity: 5, isHard: false, clutter: 0.4)
        case 13...24: spec = LevelSpec(categoryCount: 8, boxSize: 4, boxesPerCategory: 1...2, trayCapacity: 5, isHard: false, clutter: 0.5)
        case 25...40: spec = LevelSpec(categoryCount: 9, boxSize: 5, boxesPerCategory: 1...2, trayCapacity: 5, isHard: false, clutter: 0.6)
        default:
            let extra = min(5, (n - 41) / 15)
            spec = LevelSpec(categoryCount: 10 + extra, boxSize: 5, boxesPerCategory: 1...2, trayCapacity: 5, isHard: false, clutter: 0.7)
        }
        // 기믹: 레벨 16부터 먼지, 26부터 택배 상자
        if n >= 16 { spec.dust = n < 21 ? 0.06 : min(0.18, 0.08 + Double(n - 21) * 0.002) }
        if n >= 26 { spec.parcels = n < 36 ? 1 : 2 }
        if hard {
            spec.isHard = true
            spec.categoryCount = min(Catalog.all.count, spec.categoryCount + 2)
            spec.clutter = min(0.9, spec.clutter + 0.2)
        }
        return spec
    }
}

public struct Level: Sendable {
    public let number: Int
    /// 오늘의 정리면 날짜 번호 (아니면 nil)
    public var daily: Int? = nil
    public let room: String
    public let spec: LevelSpec
    /// 뒤 → 앞 순서
    public let items: [PlacedItem]
    /// 상자가 나오는 기본 순서 (보관 칸 상황에 따라 바뀔 수 있다)
    public let categoryOrder: [String]
    /// 종류마다 상자 개수
    public let boxesPerCategory: [String: Int]
    /// 풀이기가 확인한 보관 칸 최대 사용량
    public let solverTrayPeak: Int

    public var itemCount: Int { items.count }
}
