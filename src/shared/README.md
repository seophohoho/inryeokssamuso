# src/shared

서비스 간 계약과 정적 설정을 둔다. 로직은 [공용 계산](#공용-계산)만 둔다. 결정 이유는 [DECISIONS.md](../../docs/DECISIONS.md), 주소와 오류는 [API.md](../../docs/API.md)에 있다.

## 스키마

| 파일 | 내용 | 쓰는 서비스 |
|---|---|---|
| `schemas/common.json` | ID, 시각, 오류, 응답 봉투, 페이지, 사용자·기술 참조 | api, client, realtime |
| `schemas/auth.json` | 가입·로그인·재설정·탈퇴 본문, 내 정보 | api, client |
| `schemas/profile.json` | 프로필, 프로젝트, 교육생, GitHub 요약과 연동 상태 | api, client |
| `schemas/recruitment-post.json` | 모집글 | api, client |
| `schemas/contact.json` | Mattermost로 연락한 결과 | api, client |
| `schemas/contest.json` | 공모전·행사 | api, client, pipeline |
| `schemas/recommendation.json` | AI 추천 요청과 결과 | api, client |
| `schemas/character.json` | 캐릭터와 옷차림, 쓰는 노트북, 타는 탈것, 남은 튜토리얼 | api, client |
| `schemas/pet.json` | 가진 펫과 이름, 데리고 다니는 펫 | api, client, realtime |
| `schemas/choice.json` | 직무·관심 분야 선택지 | api, client |
| `schemas/shop.json` | 가진 포인트와 상품, 구매 | api, client |
| `schemas/study.json` | 공부 모드 시작과 끝 | api, client, realtime |
| `schemas/cafe.json` | 카페 음료 주문과 효과 | api, client |
| `schemas/gacha.json` | 가챠 뽑기와 결과, 티켓 지급, 상품 등급 | api, client |
| `schemas/agent.json` | Agent 대화와 스트림 이벤트 | api, client |
| `schemas/activity-log.json` | 활동 로그 파일의 한 줄 | api, pipeline |
| `schemas/static-config.json` | `config/*.json`의 형식 | api, client, realtime |
| `schemas/realtime/ticket.json` | 입장권과 룸 접속 값 | api, client, realtime |
| `schemas/realtime/channel-list.json` | 채널 목록 | client, realtime |
| `schemas/realtime/room-state.json` | 룸 상태 | client, realtime |
| `schemas/realtime/client-messages.json` | 화면 → 실시간 메시지 | client, realtime |
| `schemas/realtime/server-messages.json` | 실시간 → 화면 메시지 | client, realtime, api(채팅 기록) |
| `schemas/realtime/internal-api.json` | 실시간 → Django 내부 API 본문 | api, realtime |

## 정적 설정

| 파일 | 내용 | 읽는 서비스 |
|---|---|---|
| `config/realtime.json` | 룸 이름, 채널 수와 정원, 동기화 주기, 걷기·뛰기·탈것 속도, 탈것의 충돌 크기, 이동 보고·채팅·Django 호출의 시간 제한, 종료 코드 | client, realtime |
| `config/rooms.json` | 맵마다 바닥, 가구, 충돌 영역, 문 | client, realtime |
| `config/avatars.json` | 캐릭터 목록 | api, client, realtime |
| `config/items.json` | 상품 목록(옷, 노트북, 탈것, 펫), 쓸 수 있는 캐릭터, 가격, 가챠 등급(`grade`), 아바타를 처음 만들 때 받을 수 있는지(`starter`) | api, client |
| `config/points.json` | 아바타를 처음 만들 때 주는 포인트, 공부 모드의 분당 포인트 | api, client |
| `config/drinks.json` | 카페 음료 목록, 이름, 가격, 효과 | api, client, realtime |
| `config/gacha.json` | 가챠 한 장의 값, 매일 주는 티켓 수, 티켓 이벤트(키, 이름, 장수), 등급별 이름과 확률(%) | api, client |
| `config/seats.json` | 맵마다 앉을 수 있는 좌석 ID | realtime |
| `config/affiliations.json` | 캠퍼스, 기수, 반 선택지 | api, client |
| `config/choices.json` | 직무와 관심 분야의 기본 선택지 | client |

- Django는 `avatar_key`, `item_key`, `drink_key`를 이 파일로 검사한다.
- Django는 가입과 프로필 수정에서 `campus`, `cohort`, `class_no`를 `affiliations.json`으로 검사한다. 온보딩 저장(`PUT /me/onboarding`)도 같은 목록으로 검사한다. 목록을 바꿀 때 마이그레이션은 필요 없다.
- 직무와 관심 분야는 자유 입력이다. `choices.json`은 고르기 쉽게 보여 주는 기본 목록이고, 서버는 이 목록으로 검사하지 않는다. 화면은 이 목록 뒤에 `GET /choices`의 저장된 값을 붙인다.
- `items.json`의 키는 `부위/그림 이름`이다. 그림을 더하거나 빼면 이 파일도 함께 고친다.
- `items.json`의 상품에는 모두 `grade`를 적는다. 캐릭터마다 모든 등급에 쓸 수 있는 상품이 하나는 있어야 한다. `gacha.json`의 확률은 더해서 100이다(api 테스트가 둘 다 검사한다).
- `gacha.json`의 `event_key`는 이벤트마다 다르게 적고, 티켓을 주기 시작한 뒤에는 바꾸지 않는다. 바꾸면 이미 받은 사람이 다시 받는다.
- 노트북의 부위는 `laptop`이다. `starter`가 `true`인 첫 노트북이 기본 노트북이다. `outfit.laptop`이 없으면 서버와 화면 모두 기본 노트북으로 본다.
- 탈것의 부위는 `vehicle`이다. `outfit.vehicle`은 마지막에 고른 탈것이고, 지금 타고 있는지는 `outfit.riding`에 둔다. 내려도 `vehicle`은 남는다. `riding`이 없으면 `vehicle`이 있을 때 타는 중으로 본다. `vehicle`이 `null`이면 `riding`은 늘 `false`다. 시작 아이템인 탈것은 없다.
- 지금 탄 탈것은 `logic/room.ts`의 `ridden` 하나로 정한다. 실시간 서버와 화면이 같이 쓴다. `outfit.vehicle`만 보고 탔다고 판단하지 않는다.
- 탈것은 종류마다 상품이 하나다. 색은 상품이 아니고 `outfit.vehicle_color`(`#rrggbb`, 소문자)에 둔다. `null`이거나 없으면 원래 색이다. 실시간 서버는 이 값을 검사하지 않고 룸 상태에 싣기만 한다.
- 탄 동안의 속도는 `realtime.json`의 `ride_speeds_px_per_s`에 탈것마다 하나씩 적는다. 이름은 `outfit.vehicle`에 담기는 값과 같다. 모든 값은 뛰는 속도(`run_speed_px_per_s`)보다 커야 한다(실시간 테스트가 검사한다). 표에 없는 탈것은 걷는 속도로 본다. 그림을 내보낼 때 표가 탈것 그림 전부를 담는지 검사한다.
- 탄 동안의 속도는 `logic/room.ts`의 `rideSpeed` 하나로 정한다. 실시간 서버와 화면이 같이 쓴다.
- 차의 충돌 상자 반 너비는 `realtime.json`의 `ride_half_px`다. 가운데 크기의 반 너비는 `ride_mid_half_px`다. 걷는 사람의 반 너비는 `rooms.json`의 `half`다.
- `realtime.json`의 `ride_slim_vehicles`는 좁은 탈것(이륜, 장난감 말, 낙타, 말)의 이름 목록이다. 이름은 `outfit.vehicle`에 담기는 값과 같다. 여기 든 탈것은 속도는 다른 탈것과 같고, 충돌 상자만 걷는 사람 크기(`rooms.json`의 `half`)를 쓴다. 그림을 내보낼 때(`arts/guild_hall/src/export.py`) 이 목록이 그림 쪽의 좁은 탈것과 같은지 검사한다.
- `realtime.json`의 `ride_mid_vehicles`는 가운데 크기(`ride_mid_half_px`)를 쓰는 탈것(유니콘, 페가수스, 적토마)의 이름 목록이다. 한 탈것을 두 목록에 함께 적지 않는다. 그림을 내보낼 때 이 목록도 그림 쪽과 같은지 검사한다.
- 탄 사람의 충돌 크기는 `logic/room.ts`의 `bodyHalf` 하나로 정한다. 좁은 탈것, 가운데 크기, 차 순서로 본다. 실시간 서버와 화면이 같이 쓴다.
- 펫의 부위는 `pet`이다. `outfit`에 넣지 않고 `pet.json`의 계약으로 따로 다룬다. `pet_key`는 `item_key`에서 `pet/`를 뺀 이름이다. 시작 아이템인 펫은 없다.
- `rooms.json`의 좌석은 노트북 종류마다 펴는 그림과 타이핑 그림의 이름을 `laptop.kinds`에 담는다. 종류 이름은 `items.json`의 노트북 이름과 같다. `laptop`이 없는 좌석은 공부하지 않고 쉬는 자리다(공원 벤치).
- `drinks.json`의 음료는 살 때마다 포인트를 낸다. 옷과 달리 가진 것으로 남지 않는다. 서버는 이 파일의 가격으로 포인트를 깎고, 화면은 같은 파일로 메뉴를 그린다.
- 음료를 더하면 `arts/guild_hall/src/drinks.py`에 같은 키의 그림도 그린다. 그림이 빠지거나 남으면 그림 내보내기가 멈춘다.
- 음료마다 `minutes`(효과 시간, 분), `study_bonus_per_minute`(공부 1분마다 더 주는 포인트, 없으면 0), `speed_multiplier`(걷기와 뛰기 속도 배수, 없으면 1)를 적는다. DB에는 효과의 시작과 끝만 남고 값은 늘 이 파일에서 읽는다. 그래서 값을 바꾸면 이미 마신 사람에게도 바로 적용되고, 음료를 목록에서 빼면 그 효과도 사라진다.
- 음료를 마신 사람의 걷기와 뛰기 속도는 `logic/room.ts`의 `footSpeed` 하나로 정한다. 실시간 서버와 화면이 같이 쓴다. 탈것에는 붙지 않는다.
- `speed_multiplier`를 올릴 때는 뛰기 속도와 곱한 값이 240을 넘지 않게 한다. 넘으면 얇은 벽을 지나칠 수 있다.
- 이동 속도와 가격은 임시값이다. 해당 기능을 만들 때 바꾼다.
- `rooms.json`의 가구 그림(`pieces`)에서 `span`은 앞뒤 순서를 정하는 상자다. 없으면 첫 번째 충돌 상자를 쓴다. `veil`이 `true`인 그림은 내 캐릭터를 가리면 화면이 옅게 그린다. 두 값은 화면만 읽는다.
- `rooms.json`의 가구 그림에서 `lit`은 밤에 겹치는 켜진 불 그림의 이름과 놓을 자리(가로, 세로)다. `light`는 그 불이 비추는 크기다. `reach`는 바닥을 비추는 반지름, `base`는 그림 아래 끝에서 기둥 바닥까지, `height`는 기둥 바닥에서 전구까지, `spread`는 가운데에서 전구까지의 가로 거리, `halo`는 전구 둘레 빛 번짐의 반지름이다. `views`는 창문에 겹치는 시간대별 창밖 그림이고, 시간대마다 `lit`과 같은 모양으로 적는다. 낮은 원래 그림이라 적지 않는다. 앞에 서면 반투명해지는 문은 유리를 뚫은 그림의 이름을 `rim`에 적고, `views`에 낮(`day`)도 적는다. 맵(`rooms`)의 `outdoor`가 `true`면 실외다. 다섯 값은 화면만 읽는다.
- `rooms.json`은 손으로 고치지 않는다. 맵을 내보낼 때(`arts/guild_hall/src/export.py`) 다시 만든다.
- `seats.json`은 손으로 고치지 않는다. 맵을 내보낼 때(`arts/guild_hall/src/export.py`) 다시 만든다. `map_key`는 Tiled 맵 파일 이름이다.
- 좌석 ID는 Tiled가 의자마다 매긴 번호를 글자로 적은 것이다. 맵 안에서만 겹치지 않는다. 의자를 옮겨도 그대로이고, 지웠다가 다시 놓으면 바뀐다.
- 가구 하나가 좌석을 여러 개 가질 수 있다. `rooms.json`의 가구 그림(`pieces`)은 좌석 모양을 `seats` 배열에, 놓인 가구(`things`)는 좌석 ID를 `seat_ids` 배열에 같은 순서로 담는다. 의자는 하나, 소파와 공원 벤치는 둘이다.
- 좌석이 하나인 가구의 ID는 Tiled 번호 그대로다(`"13"`). 여럿인 가구는 번호 뒤에 순번을 붙인다(`"62-1"`, `"62-2"`). 순번은 1부터다.
- 좌표와 크기의 단위는 px이다. `x`, `y`는 왼쪽 위가 0이다. 캐릭터 좌표는 캐릭터의 가운데다.

## 공용 계산

화면과 실시간 서버가 같은 답을 내야 하는 계산은 `logic/`에 둔다.

| 파일 | 내용 | 쓰는 서비스 |
|---|---|---|
| `logic/room.ts` | `rooms.json`으로 맵 만들기, 걷기와 벽 충돌, 8방향, 움직임에서 방향 고르기 | client, realtime |

- 입력만으로 답이 정해지는 계산만 둔다. 네트워크, 파일, DB, 시계를 읽지 않고 값을 저장해 두지 않는다.
- Phaser, Colyseus, Node 모듈을 가져오지 않는다.

## 규칙

- JSON Schema 2020-12를 쓴다.
- 받는 쪽은 모르는 필드를 무시한다. 그래서 `additionalProperties: false`를 쓰지 않는다.
- TypeScript 타입은 [types/contracts.d.ts](types/contracts.d.ts)에 자동 생성한다. 손으로 고치지 않는다. Python 타입은 만들지 않는다.
- 룸 상태는 Colyseus의 상태 클래스를 손으로 쓴다. `room-state.json`과 맞춘다.
- 다른 파일은 상대 경로 `$ref`로 가리킨다. `$id`는 쓰지 않는다.
- 계약을 바꾸면 `examples`와 [API.md](../../docs/API.md)의 예시를 함께 고친다.

## 타입 생성

스키마를 바꾸면 아래를 실행하고 생성 파일을 함께 커밋한다.

```sh
cd infra/codegen
pnpm install
pnpm generate
```

- 타입 이름은 `$defs` 키를 PascalCase로 바꾼 것이다. 예: `post_summary` → `PostSummary`.
- TypeScript 기본 타입과 겹치는 `date`는 `DateString`, `error`는 `ErrorBody`로 만든다.
- `$defs` 키는 파일이 달라도 겹치면 안 된다. 겹치면 생성이 실패한다.
- 길이, 개수, 범위, 조건부 필수 규칙은 타입에 담기지 않는다. 검증에는 스키마를 쓴다.

## 실시간 메시지

Colyseus 메시지 타입 이름은 `$defs`의 키와 같다.

| 방향 | 타입 | 보내는 때 |
|---|---|---|
| 화면 → 실시간 | `move_report` | 걷기 시작, 멈춤, 방향, 뛰기가 바뀔 때. 걷는 동안은 `report_repeat_ms`마다 다시. 앉기 직전에도 한 번 |
| 화면 → 실시간 | `map_travel` | 문으로 다른 맵에 갈 때 |
| 화면 → 실시간 | `chat_send` | 채팅을 보낼 때 |
| 화면 → 실시간 | `seat_take` | 의자 가까이에서 앉을 때 |
| 화면 → 실시간 | `seat_leave` | 일어날 때 |
| 화면 → 실시간 | `popularity_vote` | 같은 맵에 있는 사람의 인기도를 올리거나 내릴 때 |
| 화면 → 실시간 | `character_changed` | 룸에 있는 동안 캐릭터나 옷을 바꿔 저장한 뒤, 탈것을 타거나 내린 뒤, 음료를 산 뒤, 닉네임을 바꾼 뒤, 펫을 데려가거나 집에 두거나 이름을 지은 뒤 |
| 화면 → 실시간 | `time_sync_request` | 서버와 시계 차이를 잴 때 |
| 실시간 → 화면 | `chat_message` | 저장에 성공한 채팅. 같은 채널 전체에 |
| 실시간 → 화면 | `chat_failed` | 저장이나 검사에 실패. 보낸 사람에게만 |
| 실시간 → 화면 | `seat_failed` | 앉지 못함. 보낸 사람에게만 |
| 실시간 → 화면 | `travel_failed` | 맵을 옮기지 못함. 보낸 사람에게만 |
| 실시간 → 화면 | `study_ended` | 일어나서 공부가 끝남. 일어난 사람에게만 |
| 실시간 → 화면 | `study_end_failed` | 공부 끝을 저장하지 못함. 일어난 사람에게만 |
| 실시간 → 화면 | `popularity_voted` | 저장에 성공한 인기도와 바뀐 합계. `client_vote_id`로 어느 요청의 답인지 알린다. 누른 사람에게만 |
| 실시간 → 화면 | `popularity_failed` | 인기도를 바꾸지 못함. `client_vote_id`로 어느 요청의 답인지 알린다. 누른 사람에게만. `VOTE_COOLDOWN`이면 `message`에 남은 시간 |
| 실시간 → 화면 | `time_sync_result` | `time_sync_request`의 답 |

### 룸과 맵

- 룸 하나가 채널 하나다. 룸은 서버가 시작할 때 채널 수만큼 만들고 없애지 않는다.
- 상태는 `maps[map_key]`마다 `players`, `seats`, `pets`로 나뉜다. `players`와 `pets`의 키는 주인의 `user_id`다. 펫을 데리고 있지 않으면 `pets`에 없다.
- 펫의 `x`, `y`는 `moved_at`(서버 시각, ms)의 자리다. 다음 값이 올 때까지 화면이 `vx`, `vy`(초당 px)로 이어 그린다. 둘 다 0이면 멈춘 것이다. 이름이 없으면 `nickname`은 빈 문자열이다.
- 펫의 `carried`가 참이면 주인 머리 위에 있다(주인이 탈것을 탔거나 `seats`에 앉은 동안). 이때 `x`, `y`는 쓰지 않고 화면이 주인을 그린 자리에서 구한다. 거짓으로 바뀔 때 주인 곁의 새 자리가 함께 온다.
- 화면은 자기가 있는 맵의 묶음만 받는다.
- 채팅은 맵과 상관없이 채널 전체에 간다.
- 가득 찬 채널은 Colyseus가 접속을 거절한다. 화면은 채널 목록을 다시 받는다.
- 같은 사용자가 다시 접속하면 옛 접속을 `close_codes.session_replaced`로 끊는다. 화면은 로그아웃하고 로그인 화면에서 다른 곳에서 접속했다고 안내한다. 들어가려는 채널이 가득 차 있으면 새 접속이 거절되고 옛 접속은 남는다.
- 들어갈 때 화면은 `ticket`과 함께 탭마다 다른 `tab_id`를 보낸다. 끊긴 뒤 저절로 다시 들어올 때는 `resume: true`를 더한다. 이때 다른 탭이 이미 접속해 있으면 실시간 서버가 `close_codes.session_replaced`로 거절한다.
- 처음 자리는 실시간 서버가 기억하는 마지막 위치, 없으면 입장권의 `position`, 그것도 없으면 로비 입구다.

### 이동

- 좌표는 화면이 정한다. 실시간 서버는 계산하지 않고 검사만 하며, 통과한 위치만 룸 상태에 넣는다.
- `move_report`는 위치(`x`, `y`), 바라보는 방향(`direction`), 걷는 방향(`heading`), 걷는 중인지(`moving`), 뛰는 중인지(`run`)를 담는다. 벽에 막혀 제자리면 `moving`은 false다.
  - 탈것을 탄 동안 `direction`은 차 머리 방향이다. 차는 늘 머리 쪽으로 가고 후진은 없어 `heading`도 같은 값이다.
- `sent_at`은 그 위치에 있던 시각이다. 화면 시계가 아니라 `time_sync_result`로 맞춘 서버 시각(ms)으로 적는다. 걷는 프레임의 보고에는 그 프레임에서 움직이기 전의 위치와 시각을 적는다.
- 속도 검사: 지난 보고와의 `sent_at` 차이에 속도를 곱한 거리보다 멀면 거절한다. 속도는 지난 보고의 `run`에 따라 `config/realtime.json`에서 읽는다. 지난 보고가 멈춤이면 그 시간은 세지 않는다.
  - 룸 상태의 옷차림이 탈것을 타는 중(`ridden`)이면 `run`을 보지 않고 `ride_speeds_px_per_s`의 그 탈것 속도로 검사한다. 화면은 탄 동안 `run`을 false로 보낸다.
  - 룸 상태의 `drink_until`이 지나지 않았으면 걷기와 뛰기 속도에 그 음료(`drink_key`)의 `speed_multiplier`를 곱해 검사한다. 화면도 자기와 남의 속도를 룸 상태의 `drink_key`와 `drink_until`로 정한다.
  - `sent_at`은 서버 시계에서 `report_timeout_ms` 전부터 200ms 뒤까지만 인정하고, 뒤로 가지 못한다.
  - 오차 몫으로 32px까지 봐준다. 쓴 만큼은 1초에 16px씩 다시 찬다.
- 벽 검사: 지난 위치에서 보고한 위치까지 곧게 이은 길이 충돌 영역이나 바닥 밖을 지나면 거절한다. 충돌 영역과 0.5px 겹치는 것과 바닥 가장자리 3px는 봐준다.
  - 탈것을 탄 사람은 `ride_half_px` 크기의 상자로 검사한다. `ride_slim_vehicles`에 든 탈것을 탄 사람은 걷는 사람과 같은 크기로, `ride_mid_vehicles`에 든 탈것을 탄 사람은 `ride_mid_half_px` 크기로 검사한다. 지난 위치에서 이미 겹쳐 있던 충돌 영역은 걷는 사람과 같이 검사에서 뺀다. 그래서 타는 순간 겹친 가구는 지나갈 수 있다.
  - 화면은 자기 속도와 크기를 룸 상태의 자기 옷차림으로 정한다. 저장한 옷차림이 아니라 실시간 서버가 검사에 쓰는 값과 맞추기 위해서다.
  - 의자에 닿는지(`seat_take`의 `TOO_FAR`)도 같은 크기로 본다.
- 탈것을 타거나 내린 지 0.3초가 되기 전에 시작한 구간(지난 보고의 `sent_at` 기준)은 바뀌기 전과 뒤 가운데 빠른 속도와 작은 크기로 검사한다. 화면은 룸 상태를 받은 뒤에야 바뀐 속도로 움직이기 때문이다. 그 뒤로는 지금 상태로만 검사한다.
- 거절하면 실시간 서버는 룸 상태의 `epoch`를 1 올리고 마지막으로 통과한 위치에 세운다. 화면은 자기 `epoch`가 바뀌면 룸 상태의 위치로 옮기고, 그 뒤 보고에 새 `epoch`를 적는다. 실시간 서버는 `epoch`가 다른 보고를 버린다.
- 실시간 서버는 마지막 보고를 받고 `report_timeout_ms`가 지나면 멈춘 것으로 본다(`moving` false). 위치는 그대로 둔다. 그래서 화면은 걷는 동안 `report_repeat_ms`마다 다시 보낸다. 창을 숨기거나 포커스를 잃으면 바로 멈춤을 보낸다.
- 룸 상태의 `moved_at`은 통과한 보고의 `sent_at`이다. 화면은 남의 캐릭터를 서버 시각보다 100ms 과거로 그린다. 보고와 보고 사이는 이어 그리고, 마지막 보고 뒤는 `heading`과 속도로 계산해 그린다(최대 `report_repeat_ms`의 2배).
- 앉아 있는 동안의 보고는 버린다.
- `map_travel`의 `map_key`는 도착할 맵이다. 실시간 서버는 지금 맵에 그곳으로 가는 문이 있는지만 본다(`INVALID_MAP`). 문까지의 거리는 보지 않는다.
- 맵을 옮기면 서버는 `epoch`를 1 올린다. 옮기기 전에 보낸 보고는 버려진다.
- 옮긴 결과는 답 메시지 없이, 내 플레이어가 도착한 맵의 `players`에 들어온 것으로 안다.

### 좌석

- 룸 상태의 `seats`는 좌석 ID → `{user_id, started_at}`이다. 빈 좌석은 키가 없다.
- `started_at`이 있으면 공부 중이다. 쉬는 자리에 앉은 사람은 `started_at`이 없고, 타이머도 보이지 않는다.
- 타이머는 `started_at`부터 센다. 화면은 `time_sync_result`의 `server_now`로 잰 시계 차이를 빼고 센다.
- 앉았는지는 답 메시지 없이 `seats`에 내 ID가 들어왔는지로 안다. 못 앉으면 `seat_failed`가 온다.
- 실시간 서버는 좌석이 `config/seats.json`에 있는지(`INVALID_SEAT`), 마지막으로 통과한 위치가 의자 가까이인지(`TOO_FAR`), 비어 있는지(`SEAT_TAKEN`)를 차례로 본다.
- 가까운지는 `config/rooms.json`의 `near`로 화면과 같은 식으로 잰다. 그래서 화면은 `seat_take` 바로 앞에 `move_report`를 한 번 보낸다.
- 일어나는 까닭이 방향키든 상호작용 키든 화면은 `seat_leave`를 보낸다. 맵을 옮기거나 나가면 실시간 서버가 자리를 비운다. 네트워크가 끊기면 `reconnect_window_ms`만큼 잡아 두었다가 비운다.
- 쉬는 자리가 아니면, 앉을 때 실시간 서버가 Django에 공부 시작을, 자리를 비우면 공부 끝을 알린다. 시작을 알리지 못하면 앉히지 않고 `STUDY_FAILED`를 보낸다.
- 끝난 결과는 `study_ended`로, 끝을 알리지 못한 것은 `study_end_failed`로 일어난 사람에게만 보낸다. 접속이 끊겨서 끝난 경우에는 보내지 않는다.
- 끝을 알리지 못해도 다시 시도하지 않는다. 그 기록은 끝나지 않은 채 남고, 다음에 시작할 때 0포인트로 버려진다. 실시간 서버가 재시작해 기록 ID를 잊은 경우도 같다.

### 채팅

- 실시간 서버는 앞뒤 공백을 지운 `content`가 비었거나 `chat_max_length`를 넘으면 `INVALID_CONTENT`를 보낸다.
- 한 사람이 `chat_min_interval_ms`보다 빨리 보내면 `TOO_FAST`를 보낸다.
- Django에 저장한 뒤에 전달한다. 저장은 채널마다 보낸 순서대로 하나씩 한다. 저장하지 못하면 `SAVE_FAILED`를 보낸다.
- `client_message_id`는 실패를 어느 메시지에 붙일지 알리는 값이다. `chat_message`에는 담기지 않는다.
- 옛 대화는 화면이 `GET /api/v1/chat-messages`로 받는다.
