# 싹정리: 방 정리 게임 — iOS

어질러진 방에서 주문 상자가 원하는 물건을 찾아 톡톡 눌러 담는 힐링 퍼즐. 방을 다 치우면 별을 받아 방을 꾸민다.
SwiftUI로 만든 네이티브 iOS 게임. 기획은 [docs/PLAN.md](docs/PLAN.md).

- Bundle ID: `com.ssakjungri.game` · 한국어
- 광고(Google Mobile Ads): 홈 배너, 클리어 3판마다 전면, 채우기·이어하기·하트·코인 2배는 보상형.
  **지금은 테스트 광고 ID** — AdMob에 앱과 광고 단위를 만든 뒤 `Ads/AdManager.swift`와 `Info.plist`의 ID를 바꾼다
- 인앱결제: `…removeads`(비소모성 ₩3,300), `…starter`(비소모성 ₩2,200, 처음 3일만: 광고 제거+코인 1,000+하트 무제한 60분), `…coins1000`/`coins4500`/`coins10000`(소모성 ₩1,500/₩5,500/₩11,000).
  TestFlight 워크플로가 App Store Connect에 상품이 없으면 만든다(`scripts/asc.py`)

## 규칙

- 위에 **주문 상자** 2개(세 번째는 코인으로 연다): "양초 0/5"처럼 종류를 요구한다. 같은 종류도 생김새가 다 다르다
- 방의 물건을 누르면 맞는 상자로, 맞는 상자가 없으면 **보관함**(5칸, 코인으로 7칸까지)으로 간다
- 상자가 다 차면 다음 주문이 나오고, 보관함에 있던 같은 종류는 자동으로 옮겨진다
- 보관함이 꽉 찬 채 맞지 않는 물건을 누르면 **실패** → 광고로 3칸 비우기(1회) / 코인으로 칸 +1 / 포기
- 방을 다 치우면 클리어: 별 1~3개(이어하기·도구를 안 쓰면 3개)와 코인. 10레벨마다 레벨 상자
- **하트**: 5개, 20분마다 1개. 레벨 21부터 실패하고 포기하면 1개 준다. 광고로 1개 / 코인으로 가득 / 레벨 상자의 무제한 30분
- **연승 보너스**: 3연승 돋보기, 5연승 + 보관함 1칸, 10연승 + 세 번째 상자
- **방 꾸미기**: 별로 가구 10곳을 바꾼다. 곳마다 스타일 3개 중 고르고, 바꾼 곳은 언제든 무료로 다시 바꾼다
- 콤보: 1.8초 안에 연달아 상자에 담으면 소리가 높아지고, 5콤보부터 코인 보너스

## 레벨

레벨은 번호를 씨앗으로 **끝없이 자동 생성**된다(`Engine/Generator.swift`). 같은 번호는 어느 기기에서나 같은 배치.
난이도는 레벨이 오를수록 종류 수·상자 크기·물건 겹침이 늘고, 10레벨부터 5의 배수는 "어려움"(보상 2배).
만든 배치는 욕심쟁이 풀이기(`Solver`)가 실제로 깰 수 있는지 확인한다 — 테스트가 앞 200레벨을 모두 검사한다.

## 그림과 소리 (모두 직접 만든 것)

```
art/items/*.svg      물건 80종 (16종류 × 5) — 손으로 쓴 SVG
art/src/living.py    거실 레이어 10곳 × 스타일 4(낡음 + 3) → art/room/*.svg
art/src/icon.py      앱 아이콘
scripts/render_art.mjs  SVG → PNG → SsakJungri/Assets.xcassets   (node scripts/render_art.mjs --sheet)
scripts/preview_svg.mjs 그린 SVG 미리보기
scripts/icon.mjs        아이콘 PNG
scripts/sounds.py       효과음 합성 → SsakJungri/Audio/*.wav
```
그림을 고치면 `python3 art/src/living.py && node scripts/render_art.mjs`. 렌더링은 Chromium(Playwright)을 쓴다.

## 앱 구성

```
SsakJungri/
  App/      SsakJungriApp · Profile(저장: 레벨·별·코인·하트·꾸미기·연승·설정)
  Engine/   Catalog(물건 종류) Rooms(방·꾸미기·물건 놓는 자리) Level(난이도) Generator+Solver
            Game(상자·보관함·실패·도구) Visibility(가려짐) Economy(가격·보상·하트·연승) RNG
  Views/    HomeView(꾸민 방이 홈) PlayView+PlayModel(판·날아가는 연출) Cards(실패·클리어·일시정지)
            Sheets(꾸미기·상점·하트·설정) RoomView(레이어 합성·알파 마스크로 누름 판정) Theme Haptics
  Audio/    Sound + wav
  Ads/ Store/
Tests/SsakJungriCoreTests/   엔진 테스트 (swift test — 리눅스에서도 돈다)
SsakJungriUITests/           시뮬레이터 스모크 테스트
```

## 빌드와 배포

`docs/RELEASE.md` — 맥 없이 GitHub Actions로 빌드·TestFlight. 서명은 `sangmin082/ios-certificates`의 fastlane match.
