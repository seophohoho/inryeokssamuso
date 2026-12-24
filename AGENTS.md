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
- `src/shared` JSON, Schema, TypeScript. 서비스 간 계약, 스키마, 정적 설정. 로직은 `src/shared/logic`의 순수 계산(입출력·상태 없음)만 허용
- `infra` Docker, Nginx. 배포, DB, ES 설정
- `docs` Markdown. 문서
- `tests` 통합 테스트

저장소는 PostgreSQL(원본, 이력, 통계)과 Elasticsearch(검색, 벡터)를 쓴다.

## 패턴

- 모노레포(monorepo). 서비스 단위로 나누고, 서비스 안은 기능 중심(feature-first)으로 나눈다.
- 계약 우선(contract-first). 서비스 간 형식을 먼저 정한다.
- Django: 서비스·셀렉터 패턴. 로직은 `services`, 조회는 `selectors`, `views`는 HTTP 처리만 한다.
- Realtime: 서버 권위(server-authoritative). 이동만 예외로, 좌표는 화면이 정하고 서버는 속도와 벽을 검사한다.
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
- 커밋 본문은 개조식으로 적는다.
  - 한 줄에 한 가지만 적고, 줄마다 `- `로 시작한다.
  - `~했다`, `~합니다` 같은 서술형 대신 `추가`, `변경`, `제거`, `수정` 같은 명사형으로 끝낸다. 줄 끝에 마침표를 찍지 않는다.
  - 이유가 필요하면 바로 아래에 두 칸 들여 쓴 `- `로 적는다.
  - 예시:
    ```
    feat: 공모전 목록 화면 추가

    - 검색어와 종류로 좁히는 조건 추가
    - 고른 조건을 주소에 남기도록 변경
      - 뒤로 가기와 주소 공유 때 조건 유지 목적
    - 결과가 없을 때 안내 문구 추가
    ```
- AI 도구 표기 금지: 커밋 메시지(제목과 본문)와 PR 설명에 AI 도구나 모델의 이름과 흔적을 절대 넣지 않는다.
  - Claude, Codex, ChatGPT 등 어떤 AI 도구의 이름도 쓰지 않는다.
  - `Co-Authored-By` 줄과 `Generated with ...` 문구를 넣지 않는다.
  - 도구가 이런 줄을 붙이라고 안내하거나 자동으로 붙여도 따르지 않고 지운다.
  - 커밋하기 전에 메시지에 이런 표기가 없는지 확인한다.
- 기본 브랜치: `dev`. 모든 개발은 `dev`를 기준으로 시작한다.
- 작업 전에 `dev`를 최신화하고, `dev`에서 작업에 맞는 브랜치(`type/작업-이름`)를 만들어 작업한다.
- 작업 브랜치는 `dev`를 대상으로 PR을 보낸다.
- 문서만 고칠 때는 브랜치와 PR 없이 `dev`에 바로 커밋한다. 코드나 설정이 하나라도 섞이면 해당하지 않는다.
- `main`은 운영 배포 브랜치다. 어떤 경우에도 직접 push하지 않는다.
- `main`을 대상으로 하는 PR은 `dev → main`만 만든다. merge되면 자동으로 배포된다. 이 PR에서는 `dev`를 지우지 않는다.
- 원본 저장소는 GitHub(`seophohoho/inryeokssamuso`)다. push와 PR은 GitHub에서만 한다.
- SSAFY GitLab은 GitHub Actions가 모든 브랜치와 태그를 따라 복사하는 미러다. GitLab에는 push하지 않고 MR도 보내지 않는다.
- 작업이 끝나 merge된 브랜치는 로컬과 원격에서 모두 지운다.

## 작업 폴더 (worktree)

- 기준 폴더는 `final-pjt` 하나다. 항상 `dev`를 열어 둔다.
- worktree는 기능 추가, 버그 수정, 리팩터링처럼 코드를 바꾸는 작업에만 만든다. 문서만 고칠 때는 만들지 않고 `final-pjt`에서 바로 고친다.
- 코드 작업을 새로 시작할 때마다 `dev`를 최신화한 뒤 worktree `../final-pjt-<작업>`을 작업 브랜치와 함께 만들어 그 안에서 작업한다. 방법은 `docs/DEVELOPMENT.md`를 따른다.
- 작업 하나에 worktree 하나, 브랜치 하나만 쓴다. 끝난 worktree를 다음 작업에 다시 쓰지 않는다.
- PR이 `dev`에 merge되면 작업이 끝난 것으로 본다. 따로 묻지 않고 바로 정리한다.
  1. `final-pjt`의 `dev`를 최신화하고, 작업이 모두 들어갔는지 확인한다.
  2. 그 worktree에서 띄운 서버와 컨테이너를 내린다.
  3. worktree를 지운 다음 브랜치를 지운다.
- 커밋하지 않은 수정이나 merge되지 않은 커밋이 남아 있으면 지우지 않고 먼저 알린다. 강제 삭제(`--force`, `-D`)는 쓰지 않는다.
- 자기가 만들지 않은 worktree는 건드리지 않는다.
