# Tiled로 맵 고치기

길드 홀 맵을 Tiled(맵 편집기)로 직접 고치고 게임에 넣는 방법이다.
화면 이름은 한국어로 설정된 Tiled 1.12 기준이다.

## 한눈에 보기

1. 원본 저장소가 아니라 **작업 폴더(worktree)** 의 `arts/guild_hall/tiled/`에서 고칠 맵을 연다. 로비는 `guild_hall_example.tmj`, 열람실은 `reading_room.tmj`, 카페는 `cafe.tmj`, 공원은 `park.tmj`다.
2. `보기 > 스냅 > 격자에 스냅`을 켠다.
3. 레이어를 먼저 고르고, 그다음에 놓거나 옮긴다.
4. `Cmd+S`로 저장한다.
5. [게임에 넣기](#게임에-넣기)의 명령 두 개를 실행한다.
6. 브라우저를 새로고침하고 직접 걸어 본다.

저장하지 않으면 게임에도, 검사에도 아무것도 반영되지 않는다.

## 화면 익히기

![Tiled 화면 모식도](guide/01_screen.png)

실제 화면을 단순하게 그린 그림이다. 패널 위치가 다르면 패널 제목을 보고 찾는다.

1. **레이어**: 투명 종이처럼 겹친 층. 지금 고를 층을 정한다.
2. **도구**: 아래 표의 단축키로 바꾼다.
3. **타일셋**: 놓을 수 있는 그림 모음.
4. **맵**: 실제로 그리는 곳.
5. **속성**: 고른 물건의 위치와 `facility` 값.
6. **메뉴**: macOS에서는 화면 맨 위에 있다.

| 하고 싶은 일           | 누를 것                     |
| ---------------------- | --------------------------- |
| 저장                   | `Cmd+S`                     |
| 되돌리기               | `Cmd+Z`                     |
| 물건 고르기, 옮기기    | `S` (오브젝트 선택)         |
| 물건 새로 놓기         | `T` (타일 삽입)             |
| 고른 물건 지우기       | `Delete`                    |
| 바닥 칠하기            | `B` (스탬프 브러쉬)         |
| 바닥 지우기            | `E` (지우개)                |
| 화면 옮기기            | `Space`를 누른 채 끌기      |
| 확대, 축소             | `Cmd`를 누른 채 휠          |
| 지금 레이어만 또렷하게 | `보기 > 현재 레이어만 강조` |

`S`와 `T`는 물건 레이어를, `B`와 `E`는 바닥이나 벽 레이어를 골랐을 때 쓴다.

## 레이어 고르기

![레이어별 물건](guide/02_layers.png)

| 레이어         | 종류 | 들어 있는 것              |
| -------------- | ---- | ------------------------- |
| `lights`       | 물건 | 조명과 벽난로의 불빛      |
| `front_walls`  | 타일 | 앞쪽 난간                 |
| `tabletop`     | 물건 | 탁자 위 소품              |
| `furniture`    | 물건 | 가구, 안내원, 양옆 게시판 |
| `wall_objects` | 물건 | 벽 게시판, 창문, 그림, 문 |
| `walls`        | 타일 | 뒤쪽 벽                   |
| `footing`      | 타일 | 방 바깥 아래쪽 받침       |
| `floor_deco`   | 타일 | 카펫, 로고 (지금은 빔)    |
| `floor`        | 타일 | 기본 바닥                 |

타일셋 이름도 레이어 이름과 거의 같다. `furniture` 레이어에는 `furniture` 타일셋의 그림을 놓는다.
카펫은 `floor` 타일셋에 있다.

## 작업별 순서

### 가구 옮기기

1. 레이어에서 `furniture`를 고른다.
2. `S`를 누르고 가구를 끌어서 옮긴다.
3. 위에 소품이 있으면 `tabletop`에서, 불빛이 있으면 `lights`에서 따로 옮긴다.

### 가구 새로 놓기

1. 레이어에서 `furniture`를 고른다.
2. 타일셋에서 `furniture` 탭을 누르고 그림을 고른다.
3. `T`를 누르고 맵에서 놓을 곳을 누른다.

그림을 고르면 속성 패널에 파일 이름이 나온다. 이름 끝의 글자는 방향이다. `_c`는 왼쪽 벽에 붙이는 그림, `_r`은 오른쪽 벽에 붙이는 그림이다.
방향을 바꿀 때는 뒤집지 말고 반대쪽 그림을 새로 놓는다.

### 카펫 고치기

1. 레이어에서 `floor_deco`를 고른다.
2. 타일셋에서 `floor` 탭을 누르고 파란 카펫 그림을 고른다.
3. `B`로 칠하고 `E`로 지운다.

카펫 테두리는 자동으로 이어지지 않는다. 가장자리에 맞는 그림을 골라야 한다.

### 로고 놓기

| 로고             | 타일셋      | 그림 이름                    | 크기                |
| ---------------- | ----------- | ---------------------------- | ------------------- |
| 세우는 큰 글자   | `furniture` | `logo_sign_c`, `logo_sign_r` | 11칸 × 1칸          |
| 책상 위 작은 것  | `tabletop`  | `item_logo_c`, `item_logo_r` | 안내 데스크의 2/3   |
| 카펫 속 로고     | `floor`     | `crest_c0r0`부터 18장        | 6칸 × 3칸           |

카펫 속 로고는 18장이 한 그림이다. 옮길 때는 18장을 한꺼번에 골라서 옮긴다.

### 열람실 책상과 의자 놓기

모두 `furniture` 타일셋에 있다. 책상과 의자는 이름 끝 글자(`_c`, `_r`)가 같은 것끼리 쓴다.

| 그림                                           | 크기       | 놓는 곳                                   |
| ---------------------------------------------- | ---------- | ----------------------------------------- |
| `reading_desk_c`, `reading_desk_r`             | 3칸 × 1칸  | 어디든                                    |
| `reading_chair_c`, `reading_chair_r`           | 1칸        | 책상 뒤쪽(화면에서 위쪽)에 바로 붙은 칸   |
| `reading_chair_back_c`, `reading_chair_back_r` | 1칸        | 책상 앞쪽(화면에서 아래쪽)에 바로 붙은 칸 |

- 책상 하나에 한쪽 3개씩, 의자를 6개까지 놓는다.
- 의자는 책상에 붙여야 한다. 떨어뜨리면 앉았을 때 노트북이 허공에 뜬다.
- `tabletop` 타일셋의 `laptop_*`은 놓지 않는다. 앉으면 게임이 그 사람의 노트북을 올린다.
- 기존 로비 가구보다 작다. 캐릭터 몸에 맞춘 크기다.
- 열람실 맵의 의자는 60개로 맞춘다. 수가 다르면 `verify.py`가 실패한다.

### 열람실 물건

| 그림                                 | 타일셋         | 크기       |
| ------------------------------------ | -------------- | ---------- |
| `long_planter_c`, `long_planter_r`   | `furniture`    | 3칸 × 1칸  |
| `locker_c`, `locker_r`               | `furniture`    | 2칸 × 1칸  |
| `water_purifier`                     | `furniture`    | 1칸        |
| `front_glass_door_c`, `front_glass_door_r` | `furniture` | 2칸 × 1칸 |
| `wall_clock_c`, `wall_clock_r`       | `wall_objects` | 1칸        |
| `felt_a`, `felt_b`, `felt_c`         | `floor`        | 1칸        |

- 긴 화분은 책상 줄 사이에 놓아 파티션으로 쓴다.
- 회색 카펫(`felt_*`)은 `floor` 레이어에 칠한다. 테두리 그림이 없어서 어느 것을 놓아도 이어진다.

### 로비 좌석과 소품

로비의 의자도 앉으면 공부가 시작된다. 베이지색 가구(소파, 안락의자, 긴 탁자, 사각 탁자)와 낮은 티테이블에 붙인 열람실 의자를 쓴다.

| 그림                                   | 타일셋      | 크기      | 자리 | 놓는 곳                                        |
| -------------------------------------- | ----------- | --------- | ---- | ---------------------------------------------- |
| `sofa_c`, `sofa_r`                     | `furniture` | 2칸 × 1칸 | 2    | 탁자 뒤쪽(화면에서 위쪽)에 바로 붙은 칸        |
| `armchair_c`, `armchair_r`             | `furniture` | 1칸       | 1    | 탁자 뒤쪽(화면에서 위쪽)에 바로 붙은 칸        |
| `armchair_back_c`, `armchair_back_r`   | `furniture` | 1칸       | 1    | 탁자 앞쪽(화면에서 아래쪽)에 바로 붙은 칸. 등을 보이고 앉는다 |
| `grand_table_c`, `grand_table_r`       | `furniture` | 3칸 × 1칸 | -    | 양옆 바닥. 소파와 안락의자가 쓰는 긴 탁자다    |
| `lounge_table`                         | `furniture` | 2칸 × 2칸 | -    | 양옆 바닥. 한 변이 소파 길이와 같은 사각 탁자다 |
| `low_tea_table`                        | `furniture` | 1칸       | -    | 양옆 바닥. 열람실 의자가 쓰는 낮은 원형 탁자다. 높이가 열람실 책상과 같다 |
| `reading_chair_c`, `reading_chair_r`   | `furniture` | 1칸       | 1    | 낮은 티테이블 뒤쪽(화면에서 위쪽)에 바로 붙은 칸 |
| `reading_chair_back_c`, `reading_chair_back_r` | `furniture` | 1칸 | 1  | 낮은 티테이블 앞쪽(화면에서 아래쪽)에 바로 붙은 칸. 등을 보이고 앉는다 |
| `lounge_planter_c`, `lounge_planter_r` | `furniture` | 2칸 × 1칸 | -    | 양옆 바닥. 카페 화분(`cafe_planter`)과 모양이 같고 상자만 베이지색이다 |
| `brochure_stand_c`, `brochure_stand_r` | `furniture` | 1칸       | -    | 벽 앞. 안내 책자 꽂이다. 책자 면이 방 안쪽을 본다 |
| `item_succulent`                       | `tabletop`  | -         | -    | 탁자 위                                        |
| `item_magazines_c`, `item_magazines_r` | `tabletop`  | -         | -    | 탁자 위                                        |

- 소파는 하나에 두 명이 앉는다. 다가가서 앉으면 가까운 빈자리에 앉는다.
- 소파와 안락의자는 긴 탁자(`grand_table`)와 사각 탁자(`lounge_table`)에만 붙인다. 열람실 책상(`reading_desk`)은 낮아서 노트북이 허공에 뜬다.
- 소파는 탁자 뒤쪽에만 놓는다. 등을 보이고 앉는 그림은 안락의자(`armchair_back`)에만 있다.
- 긴 탁자 하나에 뒤쪽 3자리(소파 1개와 안락의자 1개), 앞쪽 3자리(등 보이는 안락의자 3개)까지 붙인다.
- 사각 탁자 하나에 뒤쪽 두 변 4자리(소파 2개), 앞쪽 두 변 4자리(등 보이는 안락의자 4개)까지 붙인다. 화면에서 왼쪽 위 변에는 `sofa_c`를, 오른쪽 위 변에는 `sofa_r`을, 오른쪽 아래 변에는 `armchair_back_c`를, 왼쪽 아래 변에는 `armchair_back_r`을 붙인다.
- 긴 탁자, 소파, 안락의자는 이름 끝 글자(`_c`, `_r`)가 같은 것끼리 쓴다. 사각 탁자는 방향이 없다.
- 탁자 위 물건은 가운데에 놓는다. 의자가 붙은 변의 가장자리는 앉았을 때 노트북이 올라오는 자리다.
- 열람실 의자는 낮은 티테이블(`low_tea_table`)에만 붙인다. 티테이블(`tea_table`)은 9px 더 높아서 노트북이 탁자 밖으로 삐져나온다.
- 낮은 티테이블 하나에 4자리까지 붙인다. 화면에서 왼쪽 위 칸에는 `reading_chair_c`를, 오른쪽 위 칸에는 `reading_chair_r`을, 오른쪽 아래 칸에는 `reading_chair_back_c`를, 왼쪽 아래 칸에는 `reading_chair_back_r`을 놓는다.
- 열람실 책상은 로비에 놓지 않는다. 로비 가구보다 작아서 크기가 어긋나 보인다.
- 가구는 양옆 바닥(왼쪽 4칸, 오른쪽 4칸)에만 놓는다. 가운데 대리석 바닥은 입구에서 안내 데스크와 게시판으로 가는 길이라 비운다.
- 문 앞 칸과 게시판 앞 칸은 비운다. 막으면 `walk in and bump into`가 나온다.
- 로비 맵의 자리는 12개로 맞춘다. 소파는 2자리로 센다. 수를 바꾸려면 `verify.py`의 숫자도 함께 고친다.

### 움직이는 불 놓기

| 불             | 그림 이름                        | 놓는 곳                                         |
| -------------- | -------------------------------- | ----------------------------------------------- |
| 벽난로 속 불   | `hearth_fire_c`, `hearth_fire_r` | 벽난로 방향(`_c`, `_r`)과 같은 것을 고른다      |
| 작은 불        | `item_fire`                      | 아무 데나                                       |

1. 레이어에서 `tabletop`을 고른다.
2. 타일셋에서 `tabletop` 탭을 누르고 불 그림을 고른다.
3. `T`를 누르고 벽난로 위에 놓는다.
4. `S`로 불을 고르고 속성 패널에 X, Y를 적는다.
   - `hearth_fire_c`: 벽난로의 X 그대로, 벽난로의 Y에서 32를 뺀 값
   - `hearth_fire_r`: 벽난로의 X에서 32를 뺀 값, 벽난로의 Y 그대로

Tiled에서 불이 멈춰 있으면 `보기 > 타일 애니메이션 표시`를 켠다.
이름 끝에 `_2`부터 `_6`까지 붙은 그림은 불의 다음 장면이다. 어느 것을 놓아도 똑같이 움직인다.

### 칸에 맞추기

![스냅 비교](guide/04_snap.png)

스냅(snap)은 가까운 칸에 자동으로 붙는 기능이다.

- 가구와 벽 물건: `보기 > 스냅 > 격자에 스냅`
- 반 칸만 옮길 때: `보기 > 스냅 > 정밀 격자에 스냅`
- 탁자 위 소품과 불빛: `보기 > 스냅 > 스냅 안함`

## 누르면 열리는 물건

![facility 위치](guide/03_facility.png)

### 카페 물건

벽과 난간은 `walls` 타일셋의 `cafe_`로 시작하는 그림을 쓴다. 로비 벽(`panel_`)과 섞어 붙이지 않는다. 바닥은 `floor` 타일셋의 `cafe_plank_`(짙은 헤링본 나무)와 `cafe_terrazzo_`(테라조)를 쓴다.

| 그림                                                 | 타일셋         | 크기      | 놓는 곳                                            |
| ---------------------------------------------------- | -------------- | --------- | -------------------------------------------------- |
| `wall_cafe_door_c`, `wall_cafe_door_r`               | `wall_objects` | 2칸       | 벽. `Cafe` 간판이 문 위에 붙어 있다                |
| `front_cafe_door_c`, `front_cafe_door_r`             | `furniture`    | 2칸 × 1칸 | 난간을 두 칸 비운 가장자리 줄. 간판은 없다         |
| `wall_cafe_window_c`, `wall_cafe_window_r`           | `wall_objects` | 3칸       | 벽. 아치 창문이다                                  |
| `wall_cafe_shelf_c`, `wall_cafe_shelf_r`             | `wall_objects` | 2칸       | 벽. 나무 벽(`cafe_wood_`) 위가 어울린다            |
| `wall_menu_board_c`, `wall_menu_board_r`             | `wall_objects` | 2칸       | 벽                                                 |
| `wall_cafe_lamp_c`, `wall_cafe_lamp_r`               | `wall_objects` | 1칸       | 불빛이 그려진 벽 타일(`cafe_b_`) 칸                |
| `wall_cafe_clock_c`, `wall_cafe_mirror_c` (`_r`도)   | `wall_objects` | 1칸       | 벽                                                 |
| `wall_cafe_rack_c`, `wall_cafe_rack_r`               | `wall_objects` | 2칸       | 벽. 검은 철 선반에 텀블러와 컵이 놓여 있다         |
| `wall_cafe_ivy_c`, `wall_cafe_ivy_r`                 | `wall_objects` | 1칸       | 벽. 작은 선반에 덩굴 화분이 걸려 있다              |
| `cafe_counter_c`, `cafe_counter_r`                   | `furniture`    | 3칸 × 1칸 | 어디든                                             |
| `cafe_showcase_c`, `cafe_showcase_r`                 | `furniture`    | 2칸 × 1칸 | 카운터 옆에 한 줄로                                |
| `cafe_backbar_c`, `cafe_backbar_r`                   | `furniture`    | 3칸 × 1칸 | 벽에 붙은 줄                                       |
| `cafe_counter_one_c`, `cafe_counter_one_r`           | `furniture`    | 1칸       | 카운터를 한 칸씩 이어 붙일 때                      |
| `cafe_counter_corner`                                | `furniture`    | 1칸       | 카운터가 꺾이는 칸. `_r` 줄의 오른쪽 끝이자 `_c` 줄의 아래쪽 끝 |
| `cafe_backbar_one_c`, `cafe_backbar_one_r`           | `furniture`    | 1칸       | 벽에 붙은 줄. 점원 뒤에는 이 한 칸짜리를 쓴다      |
| `cafe_sink_c`, `cafe_sink_r`                         | `furniture`    | 1칸       | 벽에 붙은 줄. 개수대가 달린 작업대다               |
| `cafe_fridge_c`, `cafe_fridge_r`                     | `furniture`    | 1칸       | 벽에 붙은 줄. 유리문 음료 냉장고다                 |
| `cafe_cashier`                                       | `furniture`    | 1칸       | 카운터 바로 뒤 칸. 장식이고 누를 수 없다           |
| `cafe_barista`                                       | `furniture`    | 1칸       | 카운터 바로 뒤 칸. 음료를 따르며 움직인다          |
| `cafe_display_c`, `cafe_display_r`                   | `furniture`    | 2칸 × 1칸 | 어디든. 높은 진열 선반이다. 파티션으로도 쓴다      |
| `cafe_display_low_c`, `cafe_display_low_r`           | `furniture`    | 2칸 × 1칸 | 어디든. 2단 낮은 진열대다                          |
| `cafe_planter_c`, `cafe_planter_r`                   | `furniture`    | 2칸 × 1칸 | 어디든. 긴 화단이다. 낮은 칸막이로도 쓴다          |
| `cafe_palm`, `cafe_snake_plant`, `cafe_olive`        | `furniture`    | 1칸       | 어디든. 야자, 산세베리아, 올리브 나무 화분이다     |
| `cafe_table`                                         | `furniture`    | 1칸       | 어디든                                             |
| `cafe_table_long_c`, `cafe_table_long_r`             | `furniture`    | 3칸 × 1칸 | 어디든. 펜던트 조명 세 개가 같이 그려져 있다       |
| `cafe_table_rect_c`, `cafe_table_rect_r`             | `furniture`    | 2칸 × 1칸 | 어디든. 사각 탁자다                                |
| `cafe_bar_c`, `cafe_bar_r`                           | `furniture`    | 3칸 × 1칸 | 창문 아래 벽에 붙은 줄. 상판은 칸의 앞쪽 절반이다  |
| `cafe_chair_c`, `cafe_chair_r`                       | `furniture`    | 1칸       | 탁자 뒤쪽(화면에서 위쪽)에 바로 붙은 칸            |
| `cafe_chair_back_c`, `cafe_chair_back_r`             | `furniture`    | 1칸       | 탁자 앞쪽(화면에서 아래쪽)에 바로 붙은 칸          |
| `cafe_bentwood_c`, `cafe_bentwood_back_c` (`_r`도)   | `furniture`    | 1칸       | 긴 탁자 옆. 놓는 규칙은 `cafe_chair`와 같다        |
| `cafe_stool_c`, `cafe_stool_r`                       | `furniture`    | 1칸       | 창가 바 테이블 앞쪽(화면에서 아래쪽)에 바로 붙은 칸 |
| `cafe_sofa_c`, `cafe_sofa_r`                         | `furniture`    | 1칸       | 사각 탁자 뒤쪽에 바로 붙은 칸. 높은 나무 등판이 있다 |
| `cafe_sofa_back_c`, `cafe_sofa_back_r`               | `furniture`    | 1칸       | 사각 탁자 앞쪽에 바로 붙은 칸. 등판이 낮다         |
| `cafe_partition_c`, `cafe_partition_r`               | `furniture`    | 2칸 × 1칸 | 어디든. 높은 나무 파티션이다. 두 칸을 모두 막는다  |
| `cafe_partition_low_c`, `cafe_partition_low_r`       | `furniture`    | 2칸 × 1칸 | 어디든. 낮은 유리 파티션이다. 두 칸을 모두 막는다  |
| `cafe_plant`                                         | `furniture`    | 1칸       | 어디든                                             |
| `item_espresso_c`, `item_cafe_register_c` (`_r`도)   | `tabletop`     | -         | 카운터 위                                          |
| `item_cake`, `item_cafe_cup`, `item_cafe_grinder`, `item_cafe_sprig` | `tabletop` | - | 카운터나 탁자 위                                |
| `item_espresso_back_c`, `item_cafe_brewer_c`, `item_cafe_syrups_c`, `item_cafe_stand_c` (`_r`도) | `tabletop` | - | 카운터나 작업대 위. `item_espresso_back`은 손님 쪽에서 보는 머신 뒷면이다 |
| `item_cafe_blender`, `item_cafe_dispenser`, `item_cafe_tower`, `item_cafe_cups`, `item_cafe_dripper`, `item_cafe_kettle`, `item_cafe_jar`, `item_cafe_tumbler` | `tabletop` | - | 카운터나 작업대 위 |

- 카페 의자는 네 가지다. 등나무 의자(`cafe_chair`), 나무 의자(`cafe_bentwood`), 바 의자(`cafe_stool`), 소파(`cafe_sofa`). 모두 앉으면 공부가 시작된다. 놓는 규칙은 열람실 의자와 같다.
- 사각 탁자에는 긴 쪽마다 2개씩, 의자나 소파를 4개까지 붙인다.
- 소파는 한 칸이 한 자리다. 옆으로 이어 놓으면 긴 소파가 된다. 소파 칸은 통째로 막히므로 소파 끝 칸 옆에 걸어 들어갈 빈칸을 둔다.
- 작은 탁자(`cafe_table`)에는 네 방향에 하나씩, 의자를 4개까지 붙인다. `_c` 의자는 왼쪽 위와 오른쪽 아래, `_r` 의자는 오른쪽 위와 왼쪽 아래 칸이다.
- 긴 탁자에는 한쪽 3개씩 6개까지 붙인다. 탁자와 의자는 이름 끝 글자가 같은 것끼리 쓴다.
- 창가 바 테이블에는 벽 반대쪽에만 바 의자를 3개까지 붙인다. 바 의자는 벽을 보고 앉는다.
- 펜던트 조명만 따로 놓을 수 없다. 긴 탁자 그림에 들어 있다.
- 탁자 위에 물건을 놓을 때는 가운데에 놓는다. 가장자리는 앉았을 때 노트북이 올라오는 자리다.
- 카페 맵의 의자는 42개로 맞춘다. 수를 바꾸려면 `verify.py`의 숫자도 함께 고친다.
- ㄴ자 카운터는 `_r` 줄(쇼케이스, `cafe_counter_one_r`)을 놓고, 오른쪽 끝에 `cafe_counter_corner`, 그 위쪽으로 `cafe_counter_one_c`를 벽까지 잇는다. 두 줄 모두 손님 쪽 면이 화면에 보인다.
- 점원(`cafe_cashier`, `cafe_barista`)은 카운터 바로 뒤 칸에 세운다. 점원 뒤 벽 줄에는 한 칸짜리(`cafe_backbar_one`, `cafe_sink`, `cafe_fridge`)를 쓴다. 3칸 작업대 앞에서는 오른쪽 끝 칸 앞에만 세울 수 있다. 어기면 `drawn in the wrong order`가 나온다.
- 점원 바로 앞 카운터 칸과, 화면에서 점원 바로 아래에 오는 칸(모서리 칸)에는 키 큰 소품을 가운데에 놓지 않는다. 점원의 손을 가린다.
- `cafe_barista_2`부터 `cafe_barista_4`까지는 움직임의 다음 장면이다. 맵에는 `cafe_barista`만 놓는다.

게임은 그림이 아니라 `facility` 속성을 보고 창을 연다.

누를 수 있는 물건은 코드의 목록(`src/client/src/game/world/usables.ts`)이 그림 이름으로 정한다.

- 목록에서 켠 그림만 테두리가 켜지고 눌린다. 그 위에는 이름표가 항상 보인다. 가까이 가거나 가리키면 이름 아래에 누르는 방법이 함께 보인다.
- 목록에 없거나 꺼 둔 그림은 `facility` 값이 있어도 눌리지 않는다.
- 지금 켜진 것은 게시판 세 개, 안내원, 가챠 기계, 카페 점원, 유리문, 앞쪽 유리문, 카페 문, 앞쪽 카페 문, 열람실 의자, 카페 의자다.

| 물건           | `facility` 값       | 열리는 창          |
| -------------- | ------------------- | ------------------ |
| 벽의 큰 게시판 | `contest_board`     | 공모전 게시판      |
| 빨간 게시판    | `recruitment_board` | 팀원 모집 게시판   |
| 파란 게시판    | `student_board`     | 교육생 목록 게시판 |
| 안내원         | `reception`         | 안내원 챗봇        |
| 가챠 기계      | `gacha`             | 뽑기기계           |
| 카페 점원      | `cafe`              | 음료 주문          |
| 옷장           | `wardrobe`          | 옷장               |

- 지우지 말고 옮긴다. 옮기면 속성도 따라간다.
- `cafe` 값은 카페 맵의 `cafe_cashier`에 붙인다. 카운터 너머에서 눌러야 해서 닿는 거리(`near`)가 44px다. 점원은 카운터 바로 뒤 칸에 둔다.
- 게시판 세 개와 안내원, 가챠 기계의 값은 맵에 **하나씩만** 있어야 한다. 복제하면 값도 복제된다.
- 가챠 기계는 `furniture` 타일셋에 있다. 1칸이고 네 방향이 있다.
  - `gacha_machine_r`: 앞면이 화면에서 왼쪽 아래를 본다. 오른쪽 벽에 붙이는 그림이다.
  - `gacha_machine_c`: 앞면이 화면에서 오른쪽 아래를 본다. 왼쪽 벽에 붙이는 그림이다.
  - `gacha_machine_back_r`: 앞면이 화면에서 오른쪽 위를 본다. 뒷면이 보인다.
  - `gacha_machine_back_c`: 앞면이 화면에서 왼쪽 위를 본다. 뒷면이 보인다.
  - 여러 방향을 놓고 견줄 때도 `facility` 값은 하나에만 붙인다.
- 옷장은 지금 맵에 없다. 놓고 싶으면 `wardrobe` 값을 붙여 하나만 놓고, 코드의 목록에서 `wardrobe`를 켠다. 맵에 없어도 화면 아래 옷장 버튼으로 열 수 있다.
- 지웠다면 새로 놓은 뒤 다시 붙인다.
  1. `S`로 물건을 고른다.
  2. 속성 패널에서 `속성 추가`를 누른다.
  3. 이름은 `facility`, 종류는 `string`으로 만든다.
  4. 위 표의 값을 적는다.

## 다른 맵으로 가는 문

문이 어느 맵으로 가는지는 문 물건의 `to` 속성에 적는다. 값은 가려는 맵의 이름(맵 속성 `name`)이다.

| 문                 | `to` 값  |
| ------------------ | -------- |
| 왼쪽 벽의 카페 문  | `카페`   |
| 오른쪽 벽의 유리문 | `열람실` |
| 앞쪽 난간의 정문   | `공원`   |

1. `S`로 문을 고른다.
2. 속성 패널에서 `속성 추가`를 누른다.
3. 이름은 `to`, 종류는 `string`으로 만든다.
4. 가려는 맵의 이름을 적는다.

- 문 위 이름표에 이 값이 보인다. `to`가 없으면 `유리문`이나 `카페 문`으로 보인다.
- 그 이름의 맵이 있으면 문을 눌렀을 때 그 맵으로 옮겨 간다. 멀리서 눌러도 옮겨 간다.
- 옮겨 간 맵에서는 떠나온 맵으로 돌아가는 문 앞에 선다. 그래서 가는 맵에도 `to`에 떠나온 맵 이름을 적은 문이 있어야 하고, 그 문 앞 한 칸은 비워 둔다.
- 돌아오는 문이 없거나 문 앞이 막혔으면 `export.py`가 `has no free door back`을 내고 멈춘다.
- 열람실 맵은 `reading_room.tmj`다. 로비로 돌아가는 문은 아래쪽 난간 줄에 선 유리문(`front_glass_door_r`)이다. `furniture` 레이어에 있다.
- 아래쪽과 오른쪽 가장자리에는 벽이 없어 벽에 다는 유리문(`wall_glass_door`)을 쓸 수 없다. 그쪽에 입구를 내려면 맨 가장자리 줄의 난간을 두 칸 비우고 앞쪽 유리문(`front_glass_door`)을 놓는다. 그림은 벽 유리문과 같다. 아래쪽은 `_r`, 오른쪽은 `_c`를 쓴다.
- 앞쪽 유리문은 키가 커서 화면에서 바로 위쪽(왼쪽 위 대각선) 두 칸쯤을 가린다. 그 자리에는 책상과 의자를 놓지 않는다.
- 카페 맵의 배치는 Tiled에서 직접 고친다. 스크립트(`tiled.py`)는 `cafe.tmj`가 이미 있으면 덮어쓰지 않는다.
- 카페 맵은 `cafe.tmj`다. 로비로 돌아가는 문은 오른쪽 난간 줄에 선 카페 문(`front_cafe_door_c`)이다. `furniture` 레이어에 있다.
- 카페로 가는 문에는 카페 문(`wall_cafe_door`, `front_cafe_door`)을 쓴다. 놓는 규칙은 유리문과 같다.
- 공원 맵은 `park.tmj`다. 로비로 돌아가는 문은 인력싸무소 건물의 문(`park_gate_r`)이고 `furniture` 레이어에 있다. 로비 쪽 정문은 `park_front_gate_r`다.
- `to`에 적은 이름의 맵이 없으면 그 문은 눌러도 안내 문구만 나온다.

## 공원

공원은 가로세로 64칸이다. 그림은 `park` 타일셋 하나에 모두 있고 이름이 `park_`로 시작한다. 레이어도 로비와 다르다.

| 레이어         | 종류 | 들어 있는 것                                 |
| -------------- | ---- | -------------------------------------------- |
| `roofs`        | 물건 | 정자 지붕                                    |
| `front_walls`  | 타일 | 앞쪽 생울타리                                |
| `furniture`    | 물건 | 정자, 다리 난간, 나무, 등, 벤치, 건물, 문    |
| `walls`        | 타일 | 뒤쪽 돌담                                    |
| `floor_things` | 물건 | 나무 그림자, 정자 마루                       |
| `floor_deco`   | 타일 | 꽃                                           |
| `floor`        | 타일 | 잔디, 산책로, 다리 바닥, 정자 마당, 호숫가   |
| `water_deco`   | 물건 | 연잎과 물풀                                  |
| `footing`      | 타일 | 호숫가 돌벽, 다리 밑, 맵 가장자리의 흙       |
| `sunken`       | 물건 | 다리 기둥의 물에 잠긴 부분                   |
| `water`        | 타일 | 호수                                         |

- 물결과 반사는 게임이 그린다. Tiled에서는 멈춘 물만 보인다.
- `furniture`, `roofs`, `water_deco`에 놓은 물건은 물 가까이에 있으면 저절로 물에 비친다. 따로 적을 것이 없다.
- 길과 호수의 가장자리 그림은 자리마다 한 장씩 따로 그렸다. 이름 끝의 숫자 두 개가 그 그림의 칸(가로, 세로)이다. 다른 칸에 놓으면 이어지지 않는다. 길이나 호수의 모양은 `park.py`에서 고친다.
- 다리 기둥은 물 위 부분(`footing`)과 잠긴 부분(`sunken`)이 따로다. 다리를 옮기면 둘 다 옮긴다.
- 호숫가 칸(`park_shore_`로 시작)은 물에 닿는 쪽이 막혀 있다. 모양이 이어지지 않으면 사람이 물 위로 걸어 들어간다. `verify.py`가 찾아 준다.
- 나무, 정자 지붕, 로비의 정문은 내 캐릭터를 가리면 옅어진다.
- 벤치(`park_bench`로 시작)에는 두 명이 앉는다. 앉아서 쉬기만 하는 자리라 앞에 탁자를 놓지 않는다. 사람이 다가갈 자리만 비워 둔다.
- 밤에 켜지는 불은 게임이 그린다. Tiled에서는 꺼진 모습만 보인다. 등(`park_lamp`)과 석등(`park_lantern`)을 옮기거나 더하면 불빛도 따라간다. 맵 하나에 32개까지다.
- 맵 속성 `outdoor`가 켜진 맵만 실외다. 시간대에 따라 색이 뚜렷하게 바뀌고, 밤에 반딧불이와 귀뚜라미 소리가 나온다. 나머지 맵은 색만 은은하게 바뀐다. 열람실 창문(`wall_city_window`)과 카페 창문(`wall_cafe_window`), 로비 정문(`park_front_gate_r`)은 유리 너머 풍경도 바뀐다. Tiled에서는 낮 풍경만 보인다.
- Tiled에서는 봄의 모습만 보인다. 여름, 가을, 겨울과 눈밭의 색은 게임이 바꾼다. 바꿀 색은 `seasons.py`에서 고친다. 새 식물은 `park_ray.py`의 식물 색 묶음(`leaf`, `bloom` 등)으로 그려야 계절을 따라간다.
- 잎이 지는 나무는 Tiled에 나무 하나만 놓으면 된다. 게임이 줄기(`_trunk`), 잔가지(`_twigs`), 잎(`_leaves`) 그림으로 나눠 그리고, 겨울에는 잎 대신 잔가지를 보인다. 세 그림은 `park.py`가 함께 만들며, 타일셋에는 넣지 않는다.
- 나무와 덤불의 그림자는 Tiled에 놓지 않는다. 타일 속성 `shadow`가 켜진 물건은 게임이 같은 그림을 납작하게 눌러 그림자로 깐다.
- `python3 arts/guild_hall/src/park.py`는 그림과 타일셋만 다시 만든다. `--map`을 붙이면 `park.tmj`를 스크립트의 배치로 **덮어쓴다.** Tiled에서 손으로 고친 뒤에는 붙이지 않는다.

## 맵 이름

게임 화면 오른쪽 위에 보이는 맵 이름은 맵 속성 `name`에서 읽는다.

| 맵 파일                  | `name`   | 게임에 들어가는가               |
| ------------------------ | -------- | ------------------------------- |
| `guild_hall_example.tmj` | `로비`   | 들어간다                        |
| `reading_room.tmj`       | `열람실` | 들어간다                        |
| `cafe.tmj`               | `카페`   | 들어간다                        |
| `park.tmj`               | `공원`   | 들어간다                        |
| `guild_hall_empty.tmj`   | `로비`   | 안 들어간다. Tiled에서만 쓴다   |

1. 메뉴에서 `맵 > 맵 속성`을 누른다.
2. 속성 패널의 `name` 값을 고친다.
3. `name`이 없으면 `속성 추가`를 누르고 이름은 `name`, 종류는 `string`으로 만든다.

- 게임에 들어가는 맵끼리는 이름이 겹치면 안 된다. 문이 이름으로 맵을 찾기 때문이다. 겹치면 `export.py`가 `share the name`을 내고 멈춘다.
- `name`이 없으면 `export.py`가 `has no name property`를 내고 멈춘다.

## 게임이 알아보는 것

| 한 일                                | 게임에 반영                       |
| ------------------------------------ | --------------------------------- |
| 타일셋의 그림을 놓거나 옮기거나 지움 | 된다                              |
| 막히는 영역(충돌)                    | 된다. 그림마다 이미 들어 있다     |
| `facility` 속성                      | 된다                              |
| 맵 속성 `name`                       | 된다. 화면 오른쪽 위에 보인다     |
| 문의 `to` 속성                       | 된다. 문 위 이름표에 보인다       |
| 타일 애니메이션                      | 된다. 그림마다 이미 들어 있다     |
| 레이어 숨기기                        | 숨긴 레이어는 게임에서도 사라진다 |
| 크기 바꾸기, 돌리기                  | 안 된다                           |
| 사각형, 글자, 점 그리기              | 안 된다                           |

새 그림은 Tiled에서 만들 수 없다. `arts/guild_hall/src`의 스크립트로 그린 뒤 타일셋에 넣는다.

## 게임에 넣기

작업 폴더의 맨 위에서 실행한다.

```sh
python3 arts/guild_hall/src/export.py
python3 arts/guild_hall/src/verify.py
```

- `export.py`: 저장한 맵을 게임이 읽는 파일로 바꾼다. 좌석 목록(`src/shared/config/seats.json`)도 다시 만든다. 의자를 놓거나 뺐으면 이 파일도 함께 커밋한다.
- `verify.py`: 겹친 가구, 막힌 길, 빠진 `facility`, 끊긴 카펫을 찾는다.

마지막 줄의 두 숫자가 같으면(`51/51 checks passed`) 통과다. 그다음 브라우저를 새로고침한다.
새로고침해도 캐릭터나 그림이 일부만 보이면 `docker compose restart client`로 개발 서버를 다시 띄운다.

| `[FAIL]` 문구                                   | 고칠 곳                                               |
| ----------------------------------------------- | ----------------------------------------------------- |
| `stand in the same place`                       | 가구 두 개가 겹쳤다. 하나를 옮긴다                    |
| `drawn in the wrong order`                      | 가구가 너무 붙어 앞뒤가 꼬였다. 칸에 맞춰 떼어 놓는다 |
| `walk in and bump into`                         | 그 물건까지 가는 길이 막혔다. 길을 한 칸 비운다       |
| `each facility stands in the room exactly once` | `facility` 값이 빠졌거나 두 번 들어갔다               |
| `breaks toward`                                 | 카펫 테두리가 끊겼다. 맞는 그림으로 바꾼다            |
| `room differs in`                               | 두 맵의 방 모양이 다르다. 아래를 본다                 |
| `lands in front of the door back`               | `export.py`를 다시 실행한다. 그래도 나오면 문 앞을 비운다 |
| `seats.json lists exactly the chairs`           | 의자를 고친 뒤 `export.py`를 실행하지 않았다          |
| `has no desk under its laptop`                  | 의자나 소파가 책상이나 탁자에서 떨어졌다. 바로 붙인다 |
| `cannot be reached from the door`               | 그 의자까지 가는 길이 막혔다. 길을 한 칸 비운다       |
| `60 chairs`가 아닌 숫자                         | 열람실 의자 수가 60개가 아니다                        |
| `42 chairs`가 아닌 숫자                         | 카페 의자 수가 42개가 아니다                          |
| `12 chairs`가 아닌 숫자                         | 로비 자리 수가 12개가 아니다. 소파는 2자리로 센다     |
| `nobody walks out of the park or onto the water` | 호숫가, 다리 난간, 가장자리가 끊겼다. 빈 곳을 막는다  |

## 하면 안 되는 것

- `tiled.py --maps`를 실행하지 않는다. 손으로 고친 맵을 스크립트의 배치로 **덮어쓴다.**
- 로비의 `floor`, `footing`, `walls`, `front_walls`는 한쪽만 고치지 않는다. `guild_hall_empty.tmj`도 똑같이 고친다. 열람실, 카페, 공원 맵은 짝이 없다.
- 레이어 이름과 순서를 바꾸거나 새 레이어를 만들지 않는다.
- `.tsj` 파일(타일셋)은 Tiled에서 고치지 않는다. 스크립트가 다시 만든다.

## 마무리 점검

- [ ] `Cmd+S`로 저장했다.
- [ ] `export.py`를 실행했다.
- [ ] `verify.py`가 모두 통과했다.
- [ ] 입구에서 안내 데스크와 게시판 3개까지 걸어가서 `E`로 열어 봤다.
- [ ] 문을 고쳤으면 로비와 열람실, 로비와 카페, 로비와 공원을 오가 봤다.
- [ ] 바뀐 `.tmj`와 `src/client/public/game`의 파일을 함께 커밋했다.
