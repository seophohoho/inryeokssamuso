# 길드 홀 isometric 도트 그림 작업 지시서

## 목표

중세 판타지 길드 사무소 맵(내부는 넓은 성당·성지 느낌)에 쓸 isometric 도트 그림을 PIL로 직접 찍어 PNG로 만든다. 이 PNG들로 나중에 Tiled 맵을 조립한다.

## 규칙

- `arts/guild_hall/` 아래에서만 작업한다. 저장소의 다른 파일은 건드리지 않는다.
- 이 작업의 요구사항은 이 문서가 전부다. 노션 확인은 이미 끝났으니 건너뛴다.
- 코드에 주석을 달지 않는다.
- 커밋과 push는 하지 않는다. 사용자가 직접 한다.
- 도구는 Python 3과 PIL(Pillow 10.3)이다. 픽셀을 하나씩 찍어 그린다. 외부 이미지, AI 이미지 생성, 내려받은 에셋은 쓰지 않는다.
- 최종 보고는 한국어로 쓴다.

## 폴더 구조

- `arts/guild_hall/src/`: 생성 스크립트와 검증 스크립트
- `arts/guild_hall/out/floor.png`: 바닥 타일 시트
- `arts/guild_hall/out/walls.png`: 벽 타일 시트
- `arts/guild_hall/out/props/*.png`: 물체 그림 (한 파일에 하나)
- `arts/guild_hall/manifest.json`: 모든 그림의 설명 (아래 참고)
- `arts/guild_hall/preview/`: 확인용 확대 그림

## 격자와 방향

- 2:1 isometric. 바닥 타일은 64×32px 마름모다. 위 꼭짓점 (32,0), 오른 (63,16), 아래 (32,31), 왼 (0,16).
- 맵 격자에서 c(열)는 화면 오른쪽 아래로, r(행)은 화면 왼쪽 아래로 늘어난다.
- 맵의 위 꼭짓점에서 오른쪽 아래로 뻗는 가장자리(r=0)가 **NE 벽**이다. 안쪽 면이 왼쪽 아래를 향한다.
- 맵의 위 꼭짓점에서 왼쪽 아래로 뻗는 가장자리(c=0)가 **NW 벽**이다. 안쪽 면이 오른쪽 아래를 향한다.
- 빛은 왼쪽 위에서 온다. 왼쪽을 향한 면이 밝고 오른쪽을 향한 면이 어둡다. 그래서 NE 벽 안쪽 면이 밝고 NW 벽 안쪽 면이 어둡다. 모든 물체에 같은 규칙을 쓴다.

## 화풍

- 팔레트는 약 32색이다. 전체 합쳐 61색을 넘기지 않는다.
- 색마다 어두운 쪽은 보라·청색 쪽으로, 밝은 쪽은 노랑·따뜻한 쪽으로 색조를 살짝 옮긴다(hue shift).
- 외곽선은 검정이 아니라 짙은 갈보라색이다.
- 안티앨리어싱을 쓰지 않는다. 알파는 0 또는 255만 쓴다. 예외는 `light_beam`이다.
- 분위기: 차가운 대리석, 금색 장식, 진홍 카펫, 스테인드글라스 빛. 서로 어울리는 한 세트로 보여야 한다.
- 같은 면적을 단조롭게 칠하지 않는다. 디더링은 최소로 쓰고, 돌결·균열·이음매·광택으로 질감을 낸다.

## 만들 그림

### 1. `out/floor.png` (바닥, 타일 64×32, 8열)

- 대리석 4종 이상(밝은 것, 어두운 것, 균열, 이끼 낀 것 등). 어느 둘을 붙여도 이음새가 자연스러워야 한다.
- 금장 테두리 대리석 1종, 판석 1종.
- 진홍 카펫 자동 타일(autotile) 16종. 한 타일은 네 이웃(UL, UR, DR, DL: 마름모 네 변 쪽 이웃)에 카펫이 이어지는지로 정한다. 모든 조합 16개를 만들고, 각 타일이 어느 변으로 이어지는지 `connects` 목록(UL, UR, DR, DL 중)으로 manifest에 적는다. 끝과 모서리에는 금색 술 띠를 넣는다.
- 길드 문장 모자이크 2×2 타일 4장. 이름은 `emblem_c0r0`, `emblem_c1r0`, `emblem_c0r1`, `emblem_c1r1`이고, manifest에 group `emblem`과 각 타일의 `dc`, `dr`을 적는다. 네 장을 맞붙이면 문장이 끊김 없이 이어져야 한다.

### 2. `out/walls.png` (벽, 타일 64×128, 8열)

- 타일 하나는 64×128이다. 아래 32행이 바닥 마름모이고, 그 위로 벽이 96px 솟는다.
- 벽은 마름모의 해당 변을 따라 선다. NE 벽은 마름모의 위-오른쪽 변, NW 벽은 위-왼쪽 변이다.
- 종류마다 NW판과 NE판을 따로 만든다. 가로로 이어 붙이면 끊김 없어야 한다.
  - `stone_a`, `stone_b`: 돌벽 두 가지
  - `window`: 아치형 스테인드글라스 창. 바닥에 빛 얼룩이 떨어지는 느낌은 `light_beam`이 맡는다.
  - `banner`: 길드 깃발
  - `torch`: 횃불 받침
  - `corner`: 위 꼭짓점의 모서리 기둥 타일 1장
- 선택: 아치 문 등 어울리는 타일을 더 만들어도 된다.

### 3. `out/props/*.png` (물체)

- 각 파일은 투명 배경이다. 크기는 물체마다 다르다.
- **기준점 규칙**: 물체가 바닥에서 차지하는 마름모 영역(footprint)의 **가장 아래 꼭짓점**을 이미지의 아래 가운데 `(W/2, H)`에 둔다. Tiled가 이 점을 기준으로 놓고, 나중에 y값 깊이 정렬(y-sort) 기준도 이 점이다.
- 이미지 너비 W는 최소 `(c + r) × 32`다. 여기서 c, r은 footprint의 칸 수다.
- 이름 끝 `_c`는 앞면이 +c 방향(오른쪽 아래)을 보는 판, `_r`은 앞면이 +r 방향(왼쪽 아래)을 보는 판이다. NW 벽에 붙이는 가구는 `_c`, NE 벽에 붙이는 가구는 `_r`을 쓴다.

| 이름 | footprint (c×r) | 비고 |
|---|---|---|
| `pillar_marble` | 1×1 | 키 큰 대리석 기둥. 높이 160px 이상 |
| `pillar_gold` | 1×1 | 금장 기둥 |
| `quest_board_c`, `quest_board_r` | 1×2 / 2×1 | 모집 게시판. 의뢰서가 붙은 나무판 |
| `reception_counter_c`, `reception_counter_r` | 1×3 / 3×1 | 접수 카운터 |
| `long_table_c`, `long_table_r` | 1×3 / 3×1 | 긴 탁자 |
| `bench_c`, `bench_r` | 1×2 / 2×1 | 벤치 |
| `bookshelf_c`, `bookshelf_r` | 1×2 / 2×1 | 책장. 높이 128px 안팎 |
| `candelabra` | 1×1 | 촛대 |
| `potted_fern` | 1×1 | 화분 |
| `altar` | 3×2 | 제단. 위쪽 끝 중앙에 놓는다 |
| `guardian_statue` | 1×1 | 수호상. 높이 160px 이상 |
| `chest`, `barrel`, `crate_stack` | 1×1 | 소품 |
| `light_beam` | 0×0 | 스테인드글라스에서 비치는 빛줄기. 128×192. 반투명이고 충돌이 없다. 이 파일만 알파 중간값을 쓴다 |

footprint 표기는 `_c` 판 기준이다. 긴 쪽이 r 방향이라 `1×N`(c×r)이다. `_r` 판은 `N×1`이다.

## manifest.json

```json
{
  "tile": { "width": 64, "height": 32 },
  "palette": ["#rrggbb", "..."],
  "floor": { "file": "out/floor.png", "tile_width": 64, "tile_height": 32, "columns": 8,
    "tiles": [ { "id": 0, "name": "marble_a", "connects": [], "group": null, "dc": 0, "dr": 0 } ] },
  "walls": { "file": "out/walls.png", "tile_width": 64, "tile_height": 128, "columns": 8, "wall_height": 96,
    "tiles": [ { "id": 0, "name": "stone_a_nw", "side": "NW" } ] },
  "props": [
    { "name": "pillar_marble", "file": "out/props/pillar_marble.png", "width": 64, "height": 192,
      "footprint": { "c": 1, "r": 1 }, "facing": null, "collidable": true, "tall": true }
  ]
}
```

- 타일 `id`는 시트 안 번호이고 왼쪽 위에서 가로로 센다(0부터).
- 모든 그림이 빠짐없이 들어가야 한다. 이 파일로 Tiled 맵과 충돌 다각형을 만든다.

## 확인 (직접 눈으로 본다)

1. `src/verify.py`를 만들어 자동 검사한다. 모두 통과해야 한다.
   - 파일 크기와 시트 칸 수가 manifest와 맞는다.
   - 알파가 0 또는 255뿐이다(`light_beam` 제외).
   - 전체 불투명 색이 61색 이하다.
   - 바닥 타일 마름모 밖이 모두 투명하고, 바닥 타일끼리 이음새가 어긋나지 않는다.
   - 모든 물체의 `(W/2, H-1)` 근처에 불투명 픽셀이 있어 기준점 규칙을 지킨다(`light_beam` 제외).
2. `preview/`에 확대 그림을 만든다: `floor_sheet_4x.png`, `walls_sheet_4x.png`, `props_sheet_3x.png`, `palette.png`.
3. `preview/scene_test.png`: 바닥 타일, 카펫, 문장, 두 벽, 기둥 줄, 가구를 실제로 조립한 작은 홀 합성 그림을 만든다. 이음새가 끊기거나 빛 방향이 틀리거나 물체가 바닥에서 뜨면 고친다.
4. 합성 그림과 미리보기를 직접 열어 보고, 손볼 곳을 고치는 과정을 **두 번 이상** 반복한다.

## 보고 (한국어)

- 만든 파일 목록
- `manifest.json`, `preview/scene_test.png` 경로
- 검증 결과
- 아쉬운 점과 사용자가 판단할 점
