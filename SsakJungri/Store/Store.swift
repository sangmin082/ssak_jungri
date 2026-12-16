import StoreKit
import SwiftUI

/// 인앱결제: 광고 제거(비소모성) + 코인 묶음(소모성)
@MainActor
final class Store: ObservableObject {
    static let shared = Store()
    static let removeAdsID = "com.ssakjungri.game.removeads"
    /// 코인 상품 id → 코인 수
    static let coinPacks: [(id: String, coins: Int)] = [
        ("com.ssakjungri.game.coins1000", 1000),
        ("com.ssakjungri.game.coins4500", 4500),
        ("com.ssakjungri.game.coins10000", 10000),
    ]
    /// 스타터 팩 (비소모성, 처음 3일만 판다): 광고 제거 + 코인 + 하트 무제한
    static let starterID = "com.ssakjungri.game.starter"
    static let starterCoins = 1000
    static let starterHeartMinutes = 60
    static let starterWindow: TimeInterval = 72 * 3600
    static var allIDs: [String] { [removeAdsID, starterID] + coinPacks.map(\.id) }

    enum Notice: Equatable {
        case purchased
        case starter
        case coins(Int)
        case restored
        case nothingToRestore
        case unavailable
        case failed
        case pending
    }

    @Published private(set) var adsRemoved = UserDefaults.standard.bool(forKey: "adsRemoved")
    @Published private(set) var products: [String: Product] = [:]
    @Published private(set) var isBusy = false
    @Published var notice: Notice?

    /// 코인을 받았을 때 (Profile이 연결한다)
    var onCoins: ((Int) -> Void)?
    /// 하트 무제한(분)을 받았을 때
    var onUnlimitedHearts: ((Int) -> Void)?

    @Published private(set) var starterOwned = UserDefaults.standard.bool(forKey: "starterOwned")
    /// 처음 켠 때 (스타터 팩 판매 기간)
    let firstLaunch: Date = {
        if let d = UserDefaults.standard.object(forKey: "firstLaunch") as? Date { return d }
        let now = Date()
        UserDefaults.standard.set(now, forKey: "firstLaunch")
        return now
    }()

    /// 스타터 팩을 보여 줄까 (처음 3일, 아직 안 샀고, 광고 제거도 안 샀을 때)
    func starterOffered(now: Date = Date()) -> Bool {
        !starterOwned && !adsRemoved && now.timeIntervalSince(firstLaunch) < Store.starterWindow
    }

    func starterTimeLeft(now: Date = Date()) -> TimeInterval {
        max(0, Store.starterWindow - now.timeIntervalSince(firstLaunch))
    }

    private var updates: Task<Void, Never>?
    /// 이미 코인을 준 거래 (중복 지급 방지)
    private var granted = Set(UserDefaults.standard.stringArray(forKey: "grantedTransactions") ?? [])

    private init() {
        updates = Task { [weak self] in
            await self?.refreshEntitlement()
            await self?.loadProducts()
            for await result in StoreKit.Transaction.updates {
                await self?.handle(result)
            }
        }
    }

    func price(_ id: String) -> String? { products[id]?.displayPrice }

    func purchase(_ id: String) async {
        guard !isBusy else { return }
        if products[id] == nil { await loadProducts() }
        guard let product = products[id] else {
            notice = .unavailable
            return
        }
        isBusy = true
        defer { isBusy = false }
        do {
            switch try await product.purchase() {
            case .success(let result):
                if case .unverified = result { notice = .failed; return }
                await handle(result, announce: true)
            case .pending:
                notice = .pending
            case .userCancelled:
                break
            @unknown default:
                break
            }
        } catch {
            notice = .failed
        }
    }

    func restore() async {
        guard !isBusy else { return }
        isBusy = true
        defer { isBusy = false }
        try? await AppStore.sync()
        await refreshEntitlement()
        notice = adsRemoved ? .restored : .nothingToRestore
    }

    private func handle(_ result: VerificationResult<StoreKit.Transaction>, announce: Bool = false) async {
        guard case .verified(let transaction) = result else { return }
        if transaction.productID == Store.removeAdsID {
            setAdsRemoved(transaction.revocationDate == nil)
            if announce { notice = .purchased }
        } else if transaction.productID == Store.starterID {
            let ok = transaction.revocationDate == nil
            setAdsRemoved(ok || adsRemoved)
            setStarterOwned(ok)
            let key = String(transaction.id)
            if ok, !granted.contains(key) {
                granted.insert(key)
                UserDefaults.standard.set(Array(granted), forKey: "grantedTransactions")
                onCoins?(Store.starterCoins)
                onUnlimitedHearts?(Store.starterHeartMinutes)
                if announce { notice = .starter }
            }
        } else if let pack = Store.coinPacks.first(where: { $0.id == transaction.productID }) {
            let key = String(transaction.id)
            if !granted.contains(key), transaction.revocationDate == nil {
                granted.insert(key)
                UserDefaults.standard.set(Array(granted), forKey: "grantedTransactions")
                onCoins?(pack.coins)
                if announce { notice = .coins(pack.coins) }
            }
        }
        await transaction.finish()
    }

    private func loadProducts() async {
        guard products.count < Store.allIDs.count else { return }
        if let list = try? await Product.products(for: Store.allIDs) {
            for p in list { products[p.id] = p }
        }
    }

    private func refreshEntitlement() async {
        var owned = false
        for await result in StoreKit.Transaction.currentEntitlements {
            if case .verified(let transaction) = result,
               [Store.removeAdsID, Store.starterID].contains(transaction.productID), transaction.revocationDate == nil {
                owned = true
                if transaction.productID == Store.starterID { setStarterOwned(true) }
            }
        }
        setAdsRemoved(owned)
    }

    private func setStarterOwned(_ value: Bool) {
        guard starterOwned != value else { return }
        starterOwned = value
        UserDefaults.standard.set(value, forKey: "starterOwned")
    }

    private func setAdsRemoved(_ value: Bool) {
        guard adsRemoved != value else { return }
        adsRemoved = value
        UserDefaults.standard.set(value, forKey: "adsRemoved")
    }
}
