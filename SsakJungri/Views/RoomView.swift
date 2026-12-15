import SwiftUI
import UIKit

/// 방 그림 (꾸미기 레이어를 겹쳐 그린다). 방 단위 1000×1350을 받은 크기에 맞춘다.
struct RoomView: View {
    let room: Room
    /// 슬롯 → 스타일 (없으면 0)
    var styles: [String: Int]
    /// 미리보기: 이 슬롯만 다른 스타일로
    var override: (slot: String, style: Int)?

    var body: some View {
        ZStack {
            ForEach(room.layers, id: \.self) { layer in
                let style = override?.slot == layer ? override!.style : (styles[layer] ?? 0)
                Image(room.slot(layer)?.art(room: room.id, style: style) ?? "room_\(room.id)_\(layer)_\(style)")
                    .resizable()
                    .interpolation(.high)
            }
        }
        .aspectRatio(Room.width / Room.height, contentMode: .fit)
    }
}

/// 물건 그림의 알파 마스크: 누른 곳이 그림의 보이는 부분인지, 그림의 실제 바닥이 어디인지
@MainActor
final class ItemMasks {
    static let shared = ItemMasks()
    static let side = 64

    struct Mask {
        let alpha: [UInt8]
        /// 그림 안에서 실제로 그려진 맨 아래 (0...1)
        let bottom: Double
        /// 실제로 그려진 가로 가운데 (0...1)
        let centerX: Double

        func hit(u: Double, v: Double) -> Bool {
            let n = ItemMasks.side
            let x = Int(u * Double(n)), y = Int(v * Double(n))
            // 가장자리를 2칸 넓혀 작은 물건도 잘 눌리게
            for dy in -2...2 {
                for dx in -2...2 {
                    let xx = x + dx, yy = y + dy
                    if xx >= 0, yy >= 0, xx < n, yy < n, alpha[yy * n + xx] > 40 { return true }
                }
            }
            return false
        }
    }

    private var cache: [String: Mask] = [:]

    func mask(_ art: String) -> Mask {
        if let m = cache[art] { return m }
        let m = Self.build(art)
        cache[art] = m
        return m
    }

    private static func build(_ art: String) -> Mask {
        let n = side
        var alpha = [UInt8](repeating: 255, count: n * n)
        if let cg = UIImage(named: art)?.cgImage {
            var rgba = [UInt8](repeating: 0, count: n * n * 4)
            let drawn: Bool = rgba.withUnsafeMutableBytes { buffer in
                guard let ctx = CGContext(data: buffer.baseAddress, width: n, height: n, bitsPerComponent: 8, bytesPerRow: n * 4,
                                          space: CGColorSpaceCreateDeviceRGB(),
                                          bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return false }
                ctx.draw(cg, in: CGRect(x: 0, y: 0, width: n, height: n))
                return true
            }
            if drawn { alpha = (0..<(n * n)).map { rgba[$0 * 4 + 3] } }
        }
        // 비트맵 메모리는 첫 줄이 그림의 맨 위다
        let flipped = alpha
        var bottomRow = n - 1
        while bottomRow > 0 && !(0..<n).contains(where: { flipped[bottomRow * n + $0] > 40 }) { bottomRow -= 1 }
        var minX = n, maxX = 0
        for y in 0..<n { for x in 0..<n where flipped[y * n + x] > 40 { minX = min(minX, x); maxX = max(maxX, x) } }
        let cx = maxX >= minX ? (Double(minX + maxX) + 1) / 2 / Double(n) : 0.5
        return Mask(alpha: flipped, bottom: Double(bottomRow + 1) / Double(n), centerX: cx)
    }

    /// 물건이 화면에서 차지하는 자리 (방 단위): 그림 네모의 원점과, 회전 중심(바닥 가운데)의 그림 안 위치
    func frame(for item: PlacedItem) -> (origin: CGPoint, anchor: UnitPoint) {
        let m = mask(item.art)
        let origin = CGPoint(x: item.x - item.size * m.centerX, y: item.y - item.size * m.bottom)
        return (origin, UnitPoint(x: m.centerX, y: m.bottom))
    }

    /// 방 단위의 점 p가 이 물건의 그려진 부분 위인가 (cover: 위에 덮인 그림, 예: 먼지)
    func contains(_ item: PlacedItem, _ p: CGPoint, cover: String? = nil) -> Bool {
        let m = mask(item.art)
        let dx = p.x - item.x, dy = p.y - item.y
        let r = -item.rotation * .pi / 180
        let lx = dx * cos(r) - dy * sin(r), ly = dx * sin(r) + dy * cos(r)
        let u = m.centerX + lx / item.size, v = m.bottom + ly / item.size
        guard u >= 0, v >= 0, u < 1, v < 1 else { return false }
        if m.hit(u: u, v: v) { return true }
        if let cover { return mask(cover).hit(u: u, v: v) }
        return false
    }

    /// 화면에 보이는 물건의 가운데 (방 단위)
    func center(of item: PlacedItem) -> CGPoint {
        let m = mask(item.art)
        let h = item.size * m.bottom * 0.5
        let r = item.rotation * .pi / 180
        return CGPoint(x: item.x + h * sin(r), y: item.y - h * cos(r))
    }
}
