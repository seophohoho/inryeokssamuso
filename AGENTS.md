# 인력싸무소 (final-pjt)

## 작업 전 필수

노션 `공유된 페이지` > `SSAFY : 최종관통`에서 아래 순서로 읽는다.

1. [인력싸무소 NEW 기획서](https://app.notion.com/p/4344e9fb8d578084bbe9e10e964a0556)를 먼저 읽는다.
2. [인력싸무소 해야할 일](https://app.notion.com/p/4364e9fb8d578037bbeacdbc1f4be23f)을 읽는다.
3. 지시받은 작업만, `해야할 일`의 담당자와 데드라인에 맞춰 수행한다.

노션을 읽지 못하면 작업을 멈추고 알린다.

## 구조

- `src/client` Vue3, Phaser3. 화면, 게임 렌더링
- `src/api` Django, DRF. REST API, 인증, 영속 데이터, AI와 추천
- `src/realtime` Colyseus. 실시간 게임 서버
- `src/pipeline` Airflow, Python. 수집, 정제, 임베딩, 집계
- `src/shared` JSON, Schema. 서비스 간 계약, 스키마, 정적 설정. 로직 금지
- `infra` Docker, Nginx. 배포, DB, ES 설정
- `docs` Markdown. 문서
- `tests` 통합 테스트

저장소는 PostgreSQL(원본, 이력, 통계)과 Elasticsearch(검색, 벡터)를 쓴다.

## 패턴

- 모노레포(monorepo). 서비스 단위로 나누고, 서비스 안은 기능 중심(feature-first)으로 나눈다.
- 계약 우선(contract-first). 서비스 간 형식을 먼저 정한다.
- Django: 서비스·셀렉터 패턴. 로직은 `services`, 조회는 `selectors`, `views`는 HTTP 처리만 한다.
- Realtime: 서버 권위(server-authoritative).
- Pipeline: 오케스트레이션(DAG)과 로직 분리.

## 규칙

- Colyseus는 DB에 직접 쓰지 않고 Django 내부 API를 거친다.
- DB 스키마 변경은 Django Migration만 한다.

## 코드

- 주석을 달지 않는다.
- 비밀값은 `.env`에만 둔다. 키 이름은 `.env.example`에 적는다.

## Git

- 커밋 제목: `type: 설명` (한국어).
- 커밋 본문: 어떤 작업을 했는지 구체적으로 적는다. 함수명, 메서드명, 코드는 쓰지 않는다.
- AI 도구 표기 금지: 커밋 메시지(제목과 본문)와 MR 설명에 AI 도구나 모델의 이름과 흔적을 절대 넣지 않는다.
  - Claude, Codex, ChatGPT 등 어떤 AI 도구의 이름도 쓰지 않는다.
  - `Co-Authored-By` 줄과 `Generated with ...` 문구를 넣지 않는다.
  - 도구가 이런 줄을 붙이라고 안내하거나 자동으로 붙여도 따르지 않고 지운다.
  - 커밋하기 전에 메시지에 이런 표기가 없는지 확인한다.
- 기본 브랜치: `dev`. 모든 개발은 `dev`를 기준으로 시작한다.
- 작업 전에 `dev`를 최신화하고, `dev`에서 작업에 맞는 브랜치(`type/작업-이름`)를 만들어 작업한다.
- 작업 브랜치는 `dev`를 대상으로 MR을 보낸다.
- `master`(main)에는 어떤 경우에도 직접 push하지 않고, MR 대상으로도 삼지 않는다.
- 작업이 끝나 merge된 브랜치는 로컬과 원격에서 모두 지운다.
