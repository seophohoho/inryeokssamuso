# 인력싸무소 (final-pjt)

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
- 기본 브랜치: `dev`. 모든 개발은 `dev`를 기준으로 시작한다.
