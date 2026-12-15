import UIKit

@MainActor
enum Haptics {
    private static var on: Bool { Profile.shared.hapticsOn }
    static func tap() { if on { UIImpactFeedbackGenerator(style: .light).impactOccurred() } }
    static func place() { if on { UIImpactFeedbackGenerator(style: .medium).impactOccurred(intensity: 0.8) } }
    static func soft() { if on { UIImpactFeedbackGenerator(style: .soft).impactOccurred() } }
    static func success() { if on { UINotificationFeedbackGenerator().notificationOccurred(.success) } }
    static func failure() { if on { UINotificationFeedbackGenerator().notificationOccurred(.error) } }
}
