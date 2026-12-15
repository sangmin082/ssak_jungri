import AVFoundation

/// 짧은 효과음. 같은 소리가 겹쳐도 끊기지 않게 소리마다 플레이어 몇 개를 돌려 쓴다.
@MainActor
enum Sound {
    private static var players: [String: [AVAudioPlayer]] = [:]
    private static var next: [String: Int] = [:]
    private static var configured = false

    static func play(_ name: String, volume: Float = 1) {
        guard Profile.shared.soundOn else { return }
        if !configured {
            configured = true
            // 다른 앱 음악을 끄지 않는다
            try? AVAudioSession.sharedInstance().setCategory(.ambient, options: [.mixWithOthers])
        }
        if players[name] == nil {
            guard let url = Bundle.main.url(forResource: name, withExtension: "wav") else { return }
            players[name] = (0..<3).compactMap { _ in
                let p = try? AVAudioPlayer(contentsOf: url)
                p?.prepareToPlay()
                return p
            }
        }
        guard let list = players[name], !list.isEmpty else { return }
        let i = next[name, default: 0] % list.count
        next[name] = i + 1
        list[i].volume = volume
        list[i].currentTime = 0
        list[i].play()
    }

    /// 콤보가 오를수록 높은 "뽁"
    static func pop(combo: Int) { play("pop_\(min(9, max(0, combo - 1)))") }
}
