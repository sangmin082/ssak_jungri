import GoogleMobileAds
import SwiftUI

/// 광고 단위. AdMob에 이 앱의 광고 단위를 만들면 배포 빌드 값을 바꾼다
/// (지금은 둘 다 구글의 테스트 광고. 앱 ID는 Info.plist의 GADApplicationIdentifier).
enum AdConfig {
    #if DEBUG
    static let bannerID = "ca-app-pub-3940256099942544/2435281174"
    static let interstitialID = "ca-app-pub-3940256099942544/4411468910"
    static let rewardedID = "ca-app-pub-3940256099942544/1712485313"
    #else
    // TODO: AdMob에서 싹정리 광고 단위를 만든 뒤 바꾼다
    static let bannerID = "ca-app-pub-3940256099942544/2435281174"
    static let interstitialID = "ca-app-pub-3940256099942544/4411468910"
    static let rewardedID = "ca-app-pub-3940256099942544/1712485313"
    #endif

    /// UI 테스트에서는 광고를 아예 쓰지 않는다
    static var isTesting: Bool { ProcessInfo.processInfo.arguments.contains("-uiTest") }
}

/// 전면 광고와 보상형 광고를 미리 받아 두었다가 보여 준다.
@MainActor
final class AdManager: NSObject, ObservableObject, FullScreenContentDelegate {
    static let shared = AdManager()

    private var started = false
    private var interstitial: InterstitialAd?
    private var rewarded: RewardedAd?
    private var afterDismiss: (() -> Void)?
    private(set) var lastInterstitial: Date?
    @Published private(set) var rewardedReady = false

    /// 광고를 보여 줘도 되는가 (광고 제거를 샀거나 테스트 중이면 아니다)
    var isEnabled: Bool { !AdConfig.isTesting && !Store.shared.adsRemoved }

    func start() {
        guard !started, !AdConfig.isTesting else { return }
        started = true
        MobileAds.shared.start()
        loadInterstitial()
        loadRewarded()
    }

    // MARK: - 전면 광고

    /// 전면 광고를 보여 주고, 닫히면(또는 보여 줄 광고가 없으면 바로) 이어서 진행한다
    func showInterstitial(then proceed: @escaping () -> Void) {
        guard isEnabled, let ad = interstitial else {
            if isEnabled { loadInterstitial() }
            return proceed()
        }
        interstitial = nil
        lastInterstitial = Date()
        Profile.shared.didShowInterstitial()
        afterDismiss = proceed
        ad.present(from: nil)
    }

    private func loadInterstitial() {
        guard started, isEnabled, interstitial == nil else { return }
        Task {
            guard let ad = try? await InterstitialAd.load(with: AdConfig.interstitialID, request: Request()) else { return }
            ad.fullScreenContentDelegate = self
            interstitial = ad
        }
    }

    // MARK: - 보상형 광고

    /// 보상형 광고를 끝까지 보면 reward를 부른다.
    /// 광고 제거를 샀으면 광고 없이 바로 준다. 광고를 못 받았으면 그냥 준다.
    func showRewarded(reward: @escaping () -> Void) {
        guard isEnabled, let ad = rewarded else {
            if isEnabled { loadRewarded() }
            reward()
            return
        }
        rewarded = nil
        rewardedReady = false
        var earned = false
        afterDismiss = { if earned { reward() } }
        ad.present(from: nil) { earned = true }
    }

    private func loadRewarded() {
        guard started, isEnabled, rewarded == nil else { return }
        Task {
            guard let ad = try? await RewardedAd.load(with: AdConfig.rewardedID, request: Request()) else { return }
            ad.fullScreenContentDelegate = self
            rewarded = ad
            rewardedReady = true
        }
    }

    // MARK: - FullScreenContentDelegate

    nonisolated func adDidDismissFullScreenContent(_ ad: FullScreenPresentingAd) {
        Task { @MainActor in self.finishPresentation() }
    }

    nonisolated func ad(_ ad: FullScreenPresentingAd, didFailToPresentFullScreenContentWithError error: Error) {
        Task { @MainActor in self.finishPresentation() }
    }

    private func finishPresentation() {
        let next = afterDismiss
        afterDismiss = nil
        next?()
        loadInterstitial()
        loadRewarded()
    }
}

/// 화면 아래 배너. 광고 제거를 샀으면 자리를 차지하지 않는다
struct BannerAd: View {
    @ObservedObject private var store = Store.shared

    var body: some View {
        if !AdConfig.isTesting && !store.adsRemoved {
            let size = largeAnchoredAdaptiveBanner(width: UIScreen.main.bounds.width)
            BannerContainer(size: size)
                .frame(width: size.size.width, height: size.size.height)
        }
    }
}

private struct BannerContainer: UIViewRepresentable {
    let size: AdSize

    func makeUIView(context: Context) -> BannerView {
        let banner = BannerView(adSize: size)
        banner.adUnitID = AdConfig.bannerID
        banner.load(Request())
        return banner
    }

    func updateUIView(_ uiView: BannerView, context: Context) {}
}

/// 보상형 광고 버튼에 붙이는 표시 (광고 제거를 샀으면 "무료")
struct AdBadge: View {
    @ObservedObject private var store = Store.shared
    var body: some View {
        if store.adsRemoved {
            Text("무료").font(Theme.font(13)).foregroundStyle(.white)
        } else {
            Image(systemName: "play.rectangle.fill").font(.system(size: 16, weight: .bold)).foregroundStyle(.white)
        }
    }
}
