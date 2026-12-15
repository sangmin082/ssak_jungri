import Foundation

/// 물건 종류 (주문 상자가 요구하는 단위). 같은 종류의 그림이 여러 개 있다: item_<id>_<1...variants>
public struct Category: Hashable, Sendable {
    public let id: String
    public let name: String
    /// 방 단위(방 너비 1000) 기준 크기
    public let size: Double
    public let variants: Int

    public func art(_ variant: Int) -> String { "item_\(id)_\(variant)" }
}

public enum Catalog {
    public static let all: [Category] = [
        Category(id: "candle", name: "양초", size: 118, variants: 5),
        Category(id: "clock", name: "탁상시계", size: 124, variants: 5),
        Category(id: "mug", name: "머그컵", size: 104, variants: 5),
        Category(id: "book", name: "책", size: 120, variants: 5),
        Category(id: "plant", name: "화분", size: 138, variants: 5),
        Category(id: "fruit", name: "과일", size: 100, variants: 5),
        Category(id: "slipper", name: "슬리퍼", size: 124, variants: 5),
        Category(id: "sock", name: "양말", size: 104, variants: 5),
        Category(id: "toy", name: "인형", size: 128, variants: 5),
        Category(id: "cushion", name: "쿠션", size: 140, variants: 5),
        Category(id: "glasses", name: "안경", size: 108, variants: 5),
        Category(id: "remote", name: "리모컨", size: 108, variants: 5),
        Category(id: "bag", name: "가방", size: 140, variants: 5),
        Category(id: "hat", name: "모자", size: 124, variants: 5),
        Category(id: "headphones", name: "헤드폰", size: 120, variants: 5),
        Category(id: "ball", name: "공", size: 104, variants: 5),
        Category(id: "bottle", name: "물병", size: 124, variants: 5),
        Category(id: "pencil", name: "필기구", size: 118, variants: 5),
        Category(id: "shoe", name: "신발", size: 124, variants: 5),
        Category(id: "cosmetic", name: "화장품", size: 112, variants: 5),
        Category(id: "umbrella", name: "우산", size: 132, variants: 5),
        Category(id: "snack", name: "과자", size: 112, variants: 5),
    ]

    public static func category(_ id: String) -> Category? { all.first { $0.id == id } }
}
