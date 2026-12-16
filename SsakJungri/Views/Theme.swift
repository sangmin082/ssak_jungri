import SwiftUI

enum Theme {
    static let ink = Color(hex: 0x4A3426)
    static let cream = Color(hex: 0xFFF7EC)
    static let paper = Color(hex: 0xFBEBDD)
    static let pink = Color(hex: 0xFF6F92)
    static let pinkDeep = Color(hex: 0xE0456E)
    static let mint = Color(hex: 0x45CF8F)
    static let mintDeep = Color(hex: 0x1FA86C)
    static let sky = Color(hex: 0x4FA9FF)
    static let skyDeep = Color(hex: 0x2A7EE0)
    static let butter = Color(hex: 0xFFC93A)
    static let butterDeep = Color(hex: 0xF09A10)
    static let lilac = Color(hex: 0xA77DFF)
    static let lilacDeep = Color(hex: 0x7C52E6)
    static let coin = Color(hex: 0xFFC93C)
    /// 그림자·깊이용 따뜻한 갈색
    static let shade = Color(hex: 0x6B4530)
    static let paperDeep = Color(hex: 0xEBD3BE)
    static let wood = Color(hex: 0xC98E5C)
    /// 카툰 외곽선 (3D 물건 외곽선과 같은 색)
    static let line = Color(hex: 0x5A3626)
    static let heart = Color(hex: 0xFF5D73)

    static func font(_ size: CGFloat, _ weight: Font.Weight = .heavy) -> Font {
        .system(size: size, weight: weight, design: .rounded)
    }
}

extension Color {
    /// 다른 색과 섞기 (0 = 그대로, 1 = other)
    func mix(_ other: Color, _ t: Double) -> Color {
        let a = UIColor(self), b = UIColor(other)
        var r1: CGFloat = 0, g1: CGFloat = 0, b1: CGFloat = 0, a1: CGFloat = 0
        var r2: CGFloat = 0, g2: CGFloat = 0, b2: CGFloat = 0, a2: CGFloat = 0
        a.getRed(&r1, green: &g1, blue: &b1, alpha: &a1)
        b.getRed(&r2, green: &g2, blue: &b2, alpha: &a2)
        let t = CGFloat(t)
        return Color(.sRGB, red: Double(r1 + (r2 - r1) * t), green: Double(g1 + (g2 - g1) * t),
                     blue: Double(b1 + (b2 - b1) * t), opacity: Double(a1 + (a2 - a1) * t))
    }

    init(hex: UInt32, alpha: Double = 1) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255,
                  opacity: alpha)
    }
}

/// 부드러운 그림자 (테두리 선 대신 깊이로 구분한다)
extension View {
    func softShadow(_ radius: CGFloat = 10, y: CGFloat = 6, opacity: Double = 0.22) -> some View {
        shadow(color: Theme.shade.opacity(opacity), radius: radius, x: 0, y: y)
    }
}

/// 통통한 3D 버튼: 위는 밝고 아래로 진해지는 면 + 아래쪽 두께(입술). 누르면 내려앉는다
struct ChunkyButtonStyle: ButtonStyle {
    var color: Color = Theme.mint
    var deep: Color = Theme.mintDeep
    var radius: CGFloat = 18
    var depth: CGFloat = 5

    func makeBody(configuration: Configuration) -> some View {
        let pressed = configuration.isPressed
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        configuration.label
            .font(Theme.font(20))
            .foregroundStyle(.white)
            .shadow(color: Theme.line.opacity(0.85), radius: 0, x: 0, y: 2)
            .padding(.horizontal, 18)
            .padding(.vertical, 12)
            .frame(minHeight: 48)
            .background(
                shape.fill(LinearGradient(colors: [color.mix(.white, 0.22), color], startPoint: .top, endPoint: .bottom))
                    .overlay(alignment: .top) {
                        Capsule().fill(.white.opacity(0.32))
                            .frame(height: 7)
                            .padding(.horizontal, radius * 0.7)
                            .padding(.top, 4)
                    }
                    .overlay(shape.strokeBorder(.white.opacity(0.35), lineWidth: 1.5).padding(2.5))
                    .overlay(shape.strokeBorder(Theme.line, lineWidth: 2.5))
            )
            .background(
                shape.fill(deep)
                    .overlay(shape.strokeBorder(Theme.line, lineWidth: 2.5))
                    .offset(y: pressed ? 1 : depth)
                    .softShadow(6, y: pressed ? 2 : depth + 3, opacity: 0.25)
            )
            .offset(y: pressed ? depth - 1 : 0)
            .animation(.spring(response: 0.18, dampingFraction: 0.6), value: pressed)
            .onChange(of: pressed) { _, down in
                if down { Sound.play("tap"); Haptics.tap() }
            }
    }
}

extension ButtonStyle where Self == ChunkyButtonStyle {
    static func chunky(_ color: Color = Theme.mint, _ deep: Color = Theme.mintDeep, radius: CGFloat = 18) -> ChunkyButtonStyle {
        ChunkyButtonStyle(color: color, deep: deep, radius: radius)
    }
}

/// 크림색 카드: 종이처럼 살짝 두께가 있고 그림자가 진다
struct CardBackground: ViewModifier {
    var radius: CGFloat = 26
    func body(content: Content) -> some View {
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        content
            .background(
                shape.fill(LinearGradient(colors: [Theme.cream, Theme.paper], startPoint: .top, endPoint: .bottom))
                    .overlay(shape.strokeBorder(.white.opacity(0.8), lineWidth: 2))
            )
            .background(shape.fill(Theme.paperDeep).offset(y: 5))
            .softShadow(18, y: 12, opacity: 0.25)
    }
}

/// 안으로 파인 홈 (보관함 칸, 진행 막대 바탕)
struct Inset: View {
    var radius: CGFloat = 12
    var color: Color = Theme.paperDeep
    var body: some View {
        let shape = RoundedRectangle(cornerRadius: radius, style: .continuous)
        shape.fill(color)
            .overlay(shape.stroke(Theme.shade.opacity(0.28), lineWidth: 3).blur(radius: 2).offset(y: 1.5).mask(shape))
            .overlay(shape.strokeBorder(.white.opacity(0.45), lineWidth: 1).offset(y: 1).mask(shape))
    }
}

extension View {
    func card(radius: CGFloat = 26) -> some View { modifier(CardBackground(radius: radius)) }
}

/// 3D로 구운 화면 아이콘 (art3d/ui → ui_<이름>)
struct UIIcon: View {
    let name: String
    var size: CGFloat = 22
    var body: some View {
        Image("ui_\(name)").resizable().interpolation(.high).scaledToFit()
            .frame(width: size, height: size)
    }
}

struct CoinIcon: View {
    var size: CGFloat = 22
    var body: some View { UIIcon(name: "coin", size: size * 1.15) .frame(width: size, height: size) }
}

struct HeartIcon: View {
    var size: CGFloat = 22
    var body: some View { UIIcon(name: "heart", size: size * 1.15).frame(width: size, height: size) }
}

struct StarIcon: View {
    var size: CGFloat = 22
    var filled = true
    var body: some View { UIIcon(name: filled ? "star" : "star_empty", size: size * 1.15).frame(width: size, height: size) }
}

/// 위쪽 정보 알약 (하트·코인·별)
struct Pill<Icon: View>: View {
    let icon: Icon
    let text: String
    var plus: (() -> Void)?

    var body: some View {
        HStack(spacing: 6) {
            icon
            Text(text)
                .font(Theme.font(17))
                .foregroundStyle(Theme.ink)
                .monospacedDigit()
                .lineLimit(1)
                .minimumScaleFactor(0.6)
            if let plus {
                Button(action: plus) {
                    Image(systemName: "plus")
                        .font(.system(size: 12, weight: .black))
                        .foregroundStyle(.white)
                        .frame(width: 22, height: 22)
                        .background(Circle().fill(LinearGradient(colors: [Theme.mint.mix(.white, 0.2), Theme.mintDeep], startPoint: .top, endPoint: .bottom)))
                        .softShadow(2, y: 1.5, opacity: 0.3)
                }
            }
        }
        .padding(.leading, 6)
        .padding(.trailing, plus == nil ? 12 : 5)
        .padding(.vertical, 5)
        .background(Capsule().fill(Theme.cream.opacity(0.92)).overlay(Capsule().strokeBorder(.white, lineWidth: 1.5)))
        .softShadow(6, y: 3, opacity: 0.18)
    }
}

func clock(_ seconds: TimeInterval) -> String {
    let s = max(0, Int(seconds.rounded(.up)))
    return s >= 3600 ? String(format: "%d:%02d:%02d", s / 3600, s % 3600 / 60, s % 60) : String(format: "%d:%02d", s / 60, s % 60)
}
