# src/shared

서비스 간 계약과 정적 설정을 둔다. 로직은 두지 않는다. 결정 이유는 [DECISIONS.md](../../docs/DECISIONS.md), 주소와 오류는 [API.md](../../docs/API.md)에 있다.

## 스키마

| 파일 | 내용 | 쓰는 서비스 |
|---|---|---|
| `schemas/common.json` | ID, 시각, 오류, 응답 봉투, 페이지, 사용자·기술 참조 | api, client, realtime |
| `schemas/auth.json` | 가입·로그인·재설정·탈퇴 본문, 내 정보 | api, client |
| `schemas/profile.json` | 프로필, 프로젝트, 교육생, GitHub 요약 | api, client |
| `schemas/recruitment-post.json` | 모집글 | api, client |
| `schemas/contact.json` | Mattermost로 연락한 결과 | api, client |
| `schemas/contest.json` | 공모전·행사 | api, client, pipeline |
| `schemas/recommendation.json` | AI 추천 요청과 결과 | api, client |
| `schemas/character.json` | 캐릭터와 옷차림 | api, client |
| `schemas/choice.json` | 직무·관심 분야 선택지 | api, client |
| `schemas/shop.json` | 가진 포인트와 상품, 구매 | api, client |
| `schemas/study.json` | 공부 모드 시작과 끝 | api, client, realtime |
| `schemas/cafe.json` | 카페 음료 주문 | api |
| `schemas/agent.json` | Agent 대화와 스트림 이벤트 | api, client |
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
| `config/realtime.json` | 룸 이름, 채널 수와 정원, 동기화 주기, 걷기와 뛰기 속도, 종료 코드 | client, realtime |
| `config/maps.json` | 맵 크기, 시작 위치, 벽, 시설 | api, client, realtime |
| `config/avatars.json` | 캐릭터 목록 | api, client, realtime |
| `config/items.json` | 상품 목록, 입을 수 있는 캐릭터, 가격(0은 처음부터 가진 것) | api, client |
| `config/points.json` | 공부 모드의 분당 포인트와 한 번에 인정하는 최대 시간 | api, client |
| `config/drinks.json` | 카페 음료 목록, 이름, 가격 | api |
| `config/seats.json` | 맵마다 앉을 수 있는 좌석 ID | realtime |
| `config/affiliations.json` | 캠퍼스, 기수, 반 선택지 | api, client |
| `config/choices.json` | 직무와 관심 분야의 기본 선택지 | client |

- Django는 `avatar_key`, `item_key`, `drink_key`, `facility_key`, `map_key`를 이 파일로 검사한다.
- Django는 가입과 프로필 수정에서 `campus`, `cohort`, `class_no`를 `affiliations.json`으로 검사한다. 온보딩 저장(`PUT /me/onboarding`)도 같은 목록으로 검사한다. 목록을 바꿀 때 마이그레이션은 필요 없다.
- 직무와 관심 분야는 자유 입력이다. `choices.json`은 고르기 쉽게 보여 주는 기본 목록이고, 서버는 이 목록으로 검사하지 않는다. 화면은 이 목록 뒤에 `GET /choices`의 저장된 값을 붙인다.
- `items.json`의 키는 `부위/그림 이름`이다. 그림을 더하거나 빼면 이 파일도 함께 고친다.
- `drinks.json`의 음료는 살 때마다 포인트를 낸다. 옷과 달리 가진 것으로 남지 않는다. 서버는 이 파일의 가격으로 포인트를 깎는다. 주문 화면은 아직 없다.
- 맵, 시설, 이동 속도, 가격은 임시값이다. 해당 기능을 만들 때 바꾼다.
- `seats.json`은 손으로 고치지 않는다. 맵을 내보낼 때(`arts/guild_hall/src/export.py`) 다시 만든다. `map_key`는 Tiled 맵 파일 이름이다.
- 좌석 ID는 Tiled가 의자마다 매긴 번호를 글자로 적은 것이다. 맵 안에서만 겹치지 않는다. 의자를 옮겨도 그대로이고, 지웠다가 다시 놓으면 바뀐다.
- 좌표와 크기의 단위는 px이다. `x`, `y`는 왼쪽 위가 0이다. 캐릭터 좌표는 캐릭터의 가운데다.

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
| 화면 → 실시간 | `move_input` | 누른 방향키나 뛰기가 바뀔 때만 |
| 화면 → 실시간 | `chat_send` | 채팅을 보낼 때 |
| 화면 → 실시간 | `seat_take` | 의자 가까이에서 앉을 때 |
| 화면 → 실시간 | `seat_leave` | 일어날 때 |
| 실시간 → 화면 | `chat_message` | 저장에 성공한 채팅. 같은 채널에만 |
| 실시간 → 화면 | `chat_failed` | 저장이나 검사에 실패. 보낸 사람에게만 |
| 실시간 → 화면 | `seat_failed` | 앉지 못함. 보낸 사람에게만 |
| 실시간 → 화면 | `study_ended` | 일어나서 공부가 끝남. 일어난 사람에게만 |

- `move_input`은 지금 눌린 키 전체를 담는다. `seq`는 보낼 때마다 1씩 늘린다.
- `run`은 뛰기를 켰는지만 알린다. 속도 값은 보내지 않고, 실시간 서버가 `config/realtime.json`에서 읽는다.
- 키를 뗀 신호를 놓치면 캐릭터가 계속 걸어간다. 정지 처리는 실시간 서버를 만들 때 정한다.
- 좌표는 실시간 서버가 계산한다. 화면은 먼저 움직여 보이고 `input_seq`를 보고 맞춘다.
- 가득 찬 채널은 Colyseus가 접속을 거절한다. 화면은 채널 목록을 다시 받는다.
- 같은 사용자가 다시 접속하면 옛 접속을 `close_codes.session_replaced`로 끊는다. 화면은 다른 곳에서 접속했다고 안내한다.

### 좌석

- 룸 상태의 `seats`는 좌석 ID → 앉은 사용자 ID다. 빈 좌석은 키가 없다.
- 앉아 있으면 공부 중이다. 공부 중인지를 따로 적지 않는다.
- 앉았는지는 답 메시지 없이 `seats`에 내 ID가 들어왔는지로 안다. 못 앉으면 `seat_failed`가 온다.
- 실시간 서버는 좌석이 `config/seats.json`에 있는지(`INVALID_SEAT`)와 비어 있는지(`SEAT_TAKEN`)만 본다. 의자 가까이 있는지는 화면만 검사한다.
- 일어나는 까닭이 방향키든 상호작용 키든 화면은 `seat_leave`를 보낸다. 접속이 끊기면 실시간 서버가 자리를 비운다.
- 앉으면 실시간 서버가 Django에 공부 시작을, 자리를 비우면 공부 끝을 알린다. 시작을 알리지 못하면 앉히지 않고 `STUDY_FAILED`를 보낸다.
- 실시간 서버는 시작할 때 받은 공부 기록 ID를 기억했다가 끝낼 때 쓴다. 재시작해서 ID를 잊으면 그 기록은 끝나지 않은 채 남고, 다음에 시작할 때 0포인트로 버려진다.
- 끝난 결과는 `study_ended`로 일어난 사람에게만 보낸다. 내용은 `study_end_result`와 같다. 접속이 끊겨서 끝난 경우에는 보내지 않는다.
- 끝을 알리지 못했을 때 어떻게 할지는 실시간 서버를 만들 때 정한다.
- 실시간 연결을 만들기 전까지는 화면이 혼자 앉고 `POST /me/study-sessions`를 직접 부른다. 좌석이 겹치는지는 검사하지 않는다.
