import AppTrackingTransparency
import GoogleMobileAds
import SwiftUI
import UserMessagingPlatform

/// 광고 단위. 앱 ID는 Info.plist의 GADApplicationIdentifier.
/// 개발 빌드와 TestFlight 빌드는 구글 테스트 광고를 쓴다 (내 광고를 직접 누르면 계정이 정지될 수 있다).
enum AdConfig {
    private static let test = (banner: "ca-app-pub-3940256099942544/2435281174",
                               interstitial: "ca-app-pub-3940256099942544/4411468910",
                               rewarded: "ca-app-pub-3940256099942544/1712485313")
    private static let live = (banner: "ca-app-pub-1063542820867439/8597368135",
                               interstitial: "ca-app-pub-1063542820867439/8722646161",
                               rewarded: "ca-app-pub-1063542820867439/2208053758")

    /// TestFlight로 설치한 앱인가 (영수증이 sandboxReceipt)
    static let isTestFlight = Bundle.main.appStoreReceiptURL?.lastPathComponent == "sandboxReceipt"

    static var useTestAds: Bool {
        #if DEBUG
        return true
        #else
        return isTestFlight
        #endif
    }

    static var bannerID: String { useTestAds ? test.banner : live.banner }
    static var interstitialID: String { useTestAds ? test.interstitial : live.interstitial }
    static var rewardedID: String { useTestAds ? test.rewarded : live.rewarded }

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

    /// 광고 SDK를 켰는가 (동의를 받은 뒤에만 켠다)
    @Published private(set) var sdkStarted = false

    /// 앱을 켤 때: 동의 정보 확인 → (필요하면) 동의 창 → 추적 허용 창 → 광고 SDK 시작
    func start() {
        guard !started, !AdConfig.isTesting else { return }
        started = true
        ConsentInformation.shared.requestConsentInfoUpdate(with: RequestParameters()) { _ in
            Task { @MainActor in
                ConsentForm.loadAndPresentIfRequired(from: nil) { _ in
                    Task { @MainActor in
                        await self.requestTracking()
                        if ConsentInformation.shared.canRequestAds { self.startSDK() }
                    }
                }
            }
        }
        // 지난번에 이미 동의했으면 기다리지 않고 바로 시작
        if ConsentInformation.shared.canRequestAds { startSDK() }
    }

    /// 추적 허용 창 (한 번만 묻는다)
    private func requestTracking() async {
        guard ATTrackingManager.trackingAuthorizationStatus == .notDetermined else { return }
        // 동의 창이 닫히는 애니메이션과 겹치지 않게 잠깐 기다린다
        try? await Task.sleep(nanoseconds: 600_000_000)
        _ = await ATTrackingManager.requestTrackingAuthorization()
    }

    private func startSDK() {
        guard !sdkStarted else { return }
        sdkStarted = true
        MobileAds.shared.start()
        loadInterstitial()
        loadRewarded()
    }

    /// 설정 화면의 "광고 개인정보 설정" (유럽 등 필요한 지역에서만 보인다)
    var privacyOptionsRequired: Bool {
        ConsentInformation.shared.privacyOptionsRequirementStatus == .required
    }

    func showPrivacyOptions() {
        ConsentForm.presentPrivacyOptionsForm(from: nil) { _ in }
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
        guard sdkStarted, isEnabled, interstitial == nil else { return }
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
        guard sdkStarted, isEnabled, rewarded == nil else { return }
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
    @ObservedObject private var ads = AdManager.shared

    var body: some View {
        if !AdConfig.isTesting && !store.adsRemoved && ads.sdkStarted {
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
