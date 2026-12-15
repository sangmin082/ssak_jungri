import SwiftUI

enum Theme {
    static let ink = Color(hex: 0x4A3426)
    static let cream = Color(hex: 0xFFF7EC)
    static let paper = Color(hex: 0xFBEBDD)
    static let pink = Color(hex: 0xFF8FA3)
    static let pinkDeep = Color(hex: 0xE86A84)
    static let mint = Color(hex: 0x7CCFA8)
    static let mintDeep = Color(hex: 0x4FB287)
    static let sky = Color(hex: 0x7DB8F5)
    static let skyDeep = Color(hex: 0x4F92DB)
    static let butter = Color(hex: 0xFFD36E)
    static let butterDeep = Color(hex: 0xEDB23C)
    static let lilac = Color(hex: 0xB79CF2)
    static let lilacDeep = Color(hex: 0x9277D8)
    static let coin = Color(hex: 0xFFC93C)
    static let heart = Color(hex: 0xFF5D73)

    static func font(_ size: CGFloat, _ weight: Font.Weight = .heavy) -> Font {
        .system(size: size, weight: weight, design: .rounded)
    }
}

extension Color {
    init(hex: UInt32, alpha: Double = 1) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255,
                  opacity: alpha)
    }
}

/// 통통한 3D 버튼: 아래쪽에 진한 띠가 있고 누르면 내려앉는다
struct ChunkyButtonStyle: ButtonStyle {
    var color: Color = Theme.mint
    var deep: Color = Theme.mintDeep
    var radius: CGFloat = 18
    var depth: CGFloat = 5

    func makeBody(configuration: Configuration) -> some View {
        let pressed = configuration.isPressed
        configuration.label
            .font(Theme.font(20))
            .foregroundStyle(.white)
            .shadow(color: deep.opacity(0.9), radius: 0, x: 0, y: 1.5)
            .padding(.horizontal, 18)
            .padding(.vertical, 12)
            .frame(minHeight: 48)
            .background(
                RoundedRectangle(cornerRadius: radius, style: .continuous)
                    .fill(color)
                    .overlay(alignment: .top) {
                        RoundedRectangle(cornerRadius: radius, style: .continuous)
                            .fill(.white.opacity(0.25))
                            .frame(height: 14)
                            .padding(.horizontal, 8)
                            .padding(.top, 4)
                    }
            )
            .overlay(RoundedRectangle(cornerRadius: radius, style: .continuous).stroke(Theme.ink, lineWidth: 3))
            .background(
                RoundedRectangle(cornerRadius: radius, style: .continuous)
                    .fill(deep)
                    .overlay(RoundedRectangle(cornerRadius: radius, style: .continuous).stroke(Theme.ink, lineWidth: 3))
                    .offset(y: pressed ? 1 : depth)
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

/// 크림색 카드
struct CardBackground: ViewModifier {
    var radius: CGFloat = 26
    func body(content: Content) -> some View {
        content
            .background(RoundedRectangle(cornerRadius: radius, style: .continuous).fill(Theme.cream))
            .overlay(RoundedRectangle(cornerRadius: radius, style: .continuous).stroke(Theme.ink, lineWidth: 4))
            .background(RoundedRectangle(cornerRadius: radius, style: .continuous).fill(Theme.ink).offset(y: 6))
    }
}

extension View {
    func card(radius: CGFloat = 26) -> some View { modifier(CardBackground(radius: radius)) }
}

/// 코인 아이콘
struct CoinIcon: View {
    var size: CGFloat = 22
    var body: some View {
        ZStack {
            Circle().fill(Theme.coin)
            Circle().stroke(Theme.ink, lineWidth: size * 0.11)
            Circle().stroke(Theme.butterDeep, lineWidth: size * 0.08).padding(size * 0.2)
            Capsule().fill(.white.opacity(0.7)).frame(width: size * 0.12, height: size * 0.3).offset(x: -size * 0.18, y: -size * 0.1)
        }
        .frame(width: size, height: size)
    }
}

/// 하트 아이콘
struct HeartIcon: View {
    var size: CGFloat = 22
    var body: some View {
        Image(systemName: "heart.fill")
            .resizable().scaledToFit()
            .foregroundStyle(Theme.heart)
            .overlay(Image(systemName: "heart").resizable().scaledToFit().foregroundStyle(Theme.ink).fontWeight(.black))
            .frame(width: size, height: size)
    }
}

struct StarIcon: View {
    var size: CGFloat = 22
    var filled = true
    var body: some View {
        Image(systemName: "star.fill")
            .resizable().scaledToFit()
            .foregroundStyle(filled ? Theme.butter : Color(hex: 0xE6D8C6))
            .overlay(Image(systemName: "star").resizable().scaledToFit().foregroundStyle(Theme.ink).fontWeight(.black))
            .frame(width: size, height: size)
    }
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
                        .background(Circle().fill(Theme.mint))
                        .overlay(Circle().stroke(Theme.ink, lineWidth: 2))
                }
            }
        }
        .padding(.leading, 6)
        .padding(.trailing, plus == nil ? 12 : 5)
        .padding(.vertical, 5)
        .background(Capsule().fill(Theme.cream))
        .overlay(Capsule().stroke(Theme.ink, lineWidth: 3))
    }
}

func clock(_ seconds: TimeInterval) -> String {
    let s = max(0, Int(seconds.rounded(.up)))
    return s >= 3600 ? String(format: "%d:%02d:%02d", s / 3600, s % 3600 / 60, s % 60) : String(format: "%d:%02d", s / 60, s % 60)
}
