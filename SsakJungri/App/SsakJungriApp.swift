import SwiftUI

@main
struct SsakJungriApp: App {
    @StateObject private var profile = Profile.shared

    var body: some Scene {
        WindowGroup {
            HomeView()
                .environmentObject(profile)
                .onAppear {
                    Store.shared.onCoins = { Profile.shared.addCoins($0) }
                    AdManager.shared.start()
                }
        }
    }
}
