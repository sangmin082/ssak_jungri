import SwiftUI
import UserNotifications

@main
struct SsakJungriApp: App {
    @StateObject private var profile = Profile.shared
    @Environment(\.scenePhase) private var phase

    var body: some Scene {
        WindowGroup {
            HomeView()
                .environmentObject(profile)
                .onAppear {
                    Store.shared.onCoins = { Profile.shared.addCoins($0) }
                    Store.shared.onUnlimitedHearts = { Profile.shared.grantUnlimitedHearts(minutes: $0) }
                    AdManager.shared.start()
                }
                .onChange(of: phase) { _, now in
                    if now == .background { Notifier.schedule() }
                    if now == .active { UNUserNotificationCenter.current().setBadgeCount(0) }
                }
        }
    }
}
