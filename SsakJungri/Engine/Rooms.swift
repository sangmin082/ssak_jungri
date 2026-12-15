import Foundation

/// 물건을 놓을 수 있는 자리. 물건의 바닥 가운데 점이 이 사각형 안에 온다 (방 단위, 너비 1000 × 높이 1350).
public struct Surface: Sendable {
    public let x0, x1, y0, y1: Double
    /// 자리 고를 때의 비중 (넓을수록 크게)
    public let weight: Double
    /// 물건 크기 배율 (선반·창턱처럼 높은 곳은 조금 작게)
    public let scale: Double
}

/// 꾸미기 한 칸: 스타일 0은 낡은 상태, 1...3은 고를 수 있는 스타일
public struct DecorSlot: Sendable {
    public let id: String
    public let name: String
    public let cost: Int
    public let styleNames: [String]

    public func art(room: String, style: Int) -> String { "room_\(room)_\(id)_\(style)" }
}

public struct Room: Sendable {
    public let id: String
    public let name: String
    public let owner: String
    /// 그리는 순서 (뒤 → 앞)
    public let layers: [String]
    /// 꾸미는 순서
    public let slots: [DecorSlot]
    public let surfaces: [Surface]

    public static let width = 1000.0
    public static let height = 1350.0

    public var totalCost: Int { slots.reduce(0) { $0 + $1.cost } }
    /// 방마다 배치가 달라지게 씨앗에 섞는 값 (첫 방은 0)
    public var seedSalt: UInt64 {
        id == "living" ? 0 : id.utf8.reduce(UInt64(1469598103934665603)) { ($0 ^ UInt64($1)) &* 1099511628211 }
    }
    public func slot(_ id: String) -> DecorSlot? { slots.first { $0.id == id } }
}

public enum Rooms {
    public static let living = Room(
        id: "living",
        name: "자취방 거실",
        owner: "막 이사 온 하루",
        layers: ["wall", "floor", "window", "frame", "shelf", "lamp", "sofa", "plant", "rug", "table"],
        slots: [
            DecorSlot(id: "sofa", name: "소파", cost: 2, styleNames: ["하늘색", "개나리", "벨벳 핑크"]),
            DecorSlot(id: "table", name: "탁자", cost: 2, styleNames: ["원목", "하얀 원형", "민트 서랍"]),
            DecorSlot(id: "wall", name: "벽지", cost: 3, styleNames: ["크림 줄무늬", "민트 물방울", "핑크 꽃"]),
            DecorSlot(id: "floor", name: "바닥", cost: 3, styleNames: ["원목 마루", "헤링본", "체크 타일"]),
            DecorSlot(id: "window", name: "커튼", cost: 2, styleNames: ["핑크", "체크 노랑", "라일락 전구"]),
            DecorSlot(id: "rug", name: "러그", cost: 3, styleNames: ["동그란 베이지", "민트 줄무늬", "우주"]),
            DecorSlot(id: "lamp", name: "스탠드", cost: 2, styleNames: ["크림 갓", "삼각대", "버섯"]),
            DecorSlot(id: "frame", name: "액자", cost: 2, styleNames: ["하트", "산", "고양이"]),
            DecorSlot(id: "shelf", name: "선반", cost: 3, styleNames: ["하얀 선반", "아이비", "알전구"]),
            DecorSlot(id: "plant", name: "큰 화분", cost: 3, styleNames: ["고무나무", "산세베리아", "야자"]),
        ],
        surfaces: [
            Surface(x0: 620, x1: 880, y0: 428, y1: 432, weight: 0.5, scale: 0.85),  // 선반 위
            Surface(x0: 110, x1: 380, y0: 446, y1: 450, weight: 0.5, scale: 0.85),  // 창턱
            Surface(x0: 220, x1: 780, y0: 770, y1: 805, weight: 2.2, scale: 1.0),   // 소파 위
            Surface(x0: 120, x1: 880, y0: 950, y1: 985, weight: 2.0, scale: 1.0),   // 소파 앞 바닥
            Surface(x0: 300, x1: 700, y0: 990, y1: 1005, weight: 1.6, scale: 0.95), // 탁자 위
            Surface(x0: 40, x1: 250, y0: 1060, y1: 1330, weight: 1.6, scale: 1.05), // 왼쪽 바닥
            Surface(x0: 750, x1: 960, y0: 1060, y1: 1330, weight: 1.6, scale: 1.05), // 오른쪽 바닥
            Surface(x0: 250, x1: 750, y0: 1215, y1: 1335, weight: 1.8, scale: 1.05), // 탁자 앞 바닥
        ]
    )

    public static let all: [Room] = [living]
}
