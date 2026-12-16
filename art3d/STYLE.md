# 싹정리 3D 그림 규칙

목표: "AI가 뽑은 아이콘" 느낌이 아니라 **잘 만든 모바일 캐주얼 게임의 3D 소품** 느낌.
손으로 빚은 장난감/도자기처럼 둥글고 단단한 형태, 부드러운 조명, 맑은 파스텔 + 포인트 원색.

## 도구
- Blender 5 파이썬 모듈: `/tmp/claude-0/s/183007817674/scratchpad/bl/bin/python` (venv, `import bpy`)
- 공통 도구 `art3d/kit.py`: `mat`, `pattern`(dots/stripes/checker), `box`, `cyl`(r2로 원뿔대), `sphere`, `torus`, `lathe`(회전체), `group`, `studio`, `render`.
  필요하면 kit.py에 **함수를 더해도 되지만 기존 함수의 동작은 바꾸지 말 것** (다른 사람이 같이 쓴다).
- 예시: `art3d/items/mug.py` (5종). 이 수준과 분위기에 맞춘다.

## 물건
- 파일: `art3d/items/<종류>.py`, 함수 `v1()`…`v5()`. 각 함수는 원점에 물건을 만들고 끝 (조명·카메라·렌더는 build_items.py가 한다).
- 크기: 높이 대략 0.6~1.2 단위, 바닥은 z=0에 닿게. 카메라는 24° 내려다보는 정사영, 화면에 자동으로 꽉 맞춘다.
- 굽기: `BLENDER_PY=<위 python> python3 art3d/build_items.py <종류>` → `art3d/out/item_<종류>_<n>.png` (512px, 투명).
  빠른 확인은 `PX=256`. 모아 보기: `python3 art3d/sheet.py <결과.png> item_<종류>`.
- 바닥 그림자는 굽지 않는다 (앱이 그린다).
- 각 번호는 지금 2D 그림(`art/items/<종류>_<n>.svg`, 한눈에 보려면 `art/.render/sheet-items.png`)과 **같은 물건**이어야 한다
  (도감 이름이 같다). 모양·색은 3D에 맞게 더 좋게 바꿔도 된다.
- 72px로 줄여도 무엇인지 알아보여야 한다: 실루엣이 뚜렷하게, 작은 장식은 크게·적게.
- 같은 종류 5개는 색이 서로 확실히 달라야 한다 (작게 봐도 구분).

## 재질 (AI 티 안 나게)
- 순백·순흑 금지. 흰색은 `#fff6ea` 쪽, 검정은 `#2e2320` 쪽.
- 도자기·플라스틱: rough 0.25~0.4, coat 0.4~0.6. 천·털실·쿠션: rough 0.7~0.9, sheen 0.3~0.6, coat 0.
  나무: 따뜻한 갈색 rough 0.5. 금속: metal 1, rough 0.25. 유리: `trans=1, rough=0.05`.
- 무늬는 붙인 공이 아니라 `pattern()`으로 칠한다. 글자(텍스트)는 넣지 않는다.
- 각진 모서리 금지: box/cyl의 bevel을 쓰거나 lathe로 둥글게.
- 얼굴(눈·볼터치)은 인형·캐릭터 물건에만, 남발하지 않는다.
