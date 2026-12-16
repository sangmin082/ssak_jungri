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
            Surface(x0: 737, x1: 914, y0: 406, y1: 406, weight: 0.6, scale: 0.85),   // 선반 위
            Surface(x0: 136, x1: 355, y0: 460, y1: 460, weight: 0.6, scale: 0.85),   // 창턱
            Surface(x0: 290, x1: 710, y0: 636, y1: 664, weight: 2.0, scale: 0.9),    // 소파 위
            Surface(x0: 180, x1: 820, y0: 800, y1: 850, weight: 2.0, scale: 1.0),    // 소파 앞 바닥
            Surface(x0: 409, x1: 591, y0: 905, y1: 950, weight: 1.5, scale: 0.9),    // 탁자 위
            Surface(x0: 60, x1: 300, y0: 900, y1: 1290, weight: 1.6, scale: 1.05),   // 왼쪽 바닥
            Surface(x0: 700, x1: 940, y0: 900, y1: 1290, weight: 1.6, scale: 1.05),  // 오른쪽 바닥
            Surface(x0: 260, x1: 740, y0: 1150, y1: 1300, weight: 1.8, scale: 1.05), // 탁자 앞 바닥
        ]
    )

    public static let bedroom = Room(
        id: "bedroom",
        name: "대학생 침실",
        owner: "꿈 많은 대학생 소라",
        layers: ["wall", "floor", "window", "frame", "wardrobe", "desk", "bed", "lamp", "rug", "plant"],
        slots: [
            DecorSlot(id: "bed", name: "침대", cost: 3, styleNames: ["핑크 하트", "별무늬 이불", "체크 퀼트"]),
            DecorSlot(id: "wall", name: "벽지", cost: 3, styleNames: ["별밤 라벤더", "구름 하늘", "복숭아 체크"]),
            DecorSlot(id: "floor", name: "바닥", cost: 3, styleNames: ["꿀색 마루", "화이트 우드", "다이아 타일"]),
            DecorSlot(id: "wardrobe", name: "옷장", cost: 3, styleNames: ["화이트 골드", "민트 하트", "라일락 아치"]),
            DecorSlot(id: "desk", name: "책상", cost: 2, styleNames: ["원목 크림", "화이트 핑크", "하늘 노랑"]),
            DecorSlot(id: "window", name: "커튼", cost: 2, styleNames: ["레이스", "밤하늘 별", "민트 가랜드"]),
            DecorSlot(id: "rug", name: "러그", cost: 3, styleNames: ["동그란 크림", "구름", "별"]),
            DecorSlot(id: "lamp", name: "무드등", cost: 2, styleNames: ["버섯 램프", "달 무드등", "구름 조명"]),
            DecorSlot(id: "frame", name: "액자", cost: 2, styleNames: ["달과 별", "폴라로이드", "무지개"]),
            DecorSlot(id: "plant", name: "화분", cost: 2, styleNames: ["몬스테라", "선인장", "튤립"]),
        ],
        surfaces: [
            Surface(x0: 40, x1: 141, y0: 319, y1: 338, weight: 0.5, scale: 0.85),    // 옷장 위
            Surface(x0: 783, x1: 925, y0: 450, y1: 450, weight: 0.5, scale: 0.85),   // 창턱
            Surface(x0: 773, x1: 955, y0: 558, y1: 582, weight: 1.1, scale: 0.9),    // 책상 위
            Surface(x0: 237, x1: 310, y0: 600, y1: 600, weight: 0.4, scale: 0.85),   // 협탁 위
            Surface(x0: 393, x1: 674, y0: 671, y1: 791, weight: 2.3, scale: 1.0),    // 침대 이불 위
            Surface(x0: 52, x1: 275, y0: 755, y1: 919, weight: 1.4, scale: 1.0),     // 옷장·협탁 앞 바닥
            Surface(x0: 792, x1: 920, y0: 851, y1: 1076, weight: 1.8, scale: 1.05),  // 책상 앞 오른쪽 바닥
            Surface(x0: 288, x1: 791, y0: 985, y1: 1256, weight: 3.0, scale: 1.05),  // 침대 앞 바닥 (러그)
        ]
    )

    public static let kitchen = Room(
        id: "kitchen",
        name: "할머니 주방",
        owner: "요리하는 할머니 순자",
        layers: ["wall", "floor", "rug", "window", "cabinet", "counter", "fridge", "shelf", "table", "lamp"],
        slots: [
            DecorSlot(id: "counter", name: "조리대", cost: 3, styleNames: ["원목 상판", "민트 대리석", "체리 레몬"]),
            DecorSlot(id: "fridge", name: "냉장고", cost: 3, styleNames: ["민트 레트로", "딸기 우유", "하늘 스티커"]),
            DecorSlot(id: "wall", name: "타일 벽", cost: 3, styleNames: ["크림 서브웨이", "하늘 꽃타일", "레몬 체크"]),
            DecorSlot(id: "table", name: "식탁", cost: 2, styleNames: ["깅엄 식탁보", "민트 런너", "레이스 원목"]),
            DecorSlot(id: "floor", name: "바닥", cost: 3, styleNames: ["원목 마루", "테라코타 타일", "하늘 다이아"]),
            DecorSlot(id: "window", name: "카페 커튼", cost: 2, styleNames: ["빨간 깅엄", "레몬 레이스", "민트 꽃무늬"]),
            DecorSlot(id: "cabinet", name: "찬장", cost: 2, styleNames: ["크림 원목", "민트 유리문", "핑크 하트"]),
            DecorSlot(id: "lamp", name: "펜던트 등", cost: 2, styleNames: ["라탄 돔", "법랑 갓", "튤립"]),
            DecorSlot(id: "rug", name: "러그", cost: 3, styleNames: ["무지개 땋은 러그", "줄무늬 러그", "꽃잎 러그"]),
            DecorSlot(id: "shelf", name: "선반", cost: 2, styleNames: ["원목 컵걸이", "허브 다발", "하트 가랜드"]),
        ],
        surfaces: [
            Surface(x0: 358, x1: 543, y0: 448, y1: 451, weight: 0.6, scale: 0.85),   // 창턱
            Surface(x0: 640, x1: 745, y0: 326, y1: 329, weight: 0.4, scale: 0.85),   // 선반 윗칸
            Surface(x0: 635, x1: 736, y0: 433, y1: 436, weight: 0.4, scale: 0.85),   // 선반 아랫칸
            Surface(x0: 848, x1: 948, y0: 364, y1: 372, weight: 0.5, scale: 0.85),   // 냉장고 위
            Surface(x0: 77, x1: 361, y0: 530, y1: 549, weight: 1.2, scale: 0.95),    // 조리대 왼쪽
            Surface(x0: 543, x1: 740, y0: 530, y1: 549, weight: 1.0, scale: 0.95),   // 조리대 오른쪽
            Surface(x0: 366, x1: 634, y0: 808, y1: 881, weight: 1.5, scale: 0.95),   // 식탁 위
            Surface(x0: 68, x1: 183, y0: 755, y1: 795, weight: 1.0, scale: 1.0),     // 조리대 앞 바닥
            Surface(x0: 820, x1: 934, y0: 768, y1: 802, weight: 1.0, scale: 1.0),    // 냉장고 앞 바닥
            Surface(x0: 53, x1: 173, y0: 896, y1: 1222, weight: 1.2, scale: 1.05),   // 왼쪽 바닥
            Surface(x0: 827, x1: 947, y0: 896, y1: 1222, weight: 1.2, scale: 1.05),  // 오른쪽 바닥
            Surface(x0: 205, x1: 795, y0: 1167, y1: 1280, weight: 1.7, scale: 1.05), // 식탁 앞 바닥
        ]
    )

    public static let all: [Room] = [living, bedroom, kitchen]
}
