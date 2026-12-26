# 개발 환경

결정 이유는 [DECISIONS.md](DECISIONS.md), API는 [API.md](API.md), 테이블은 [ERD.md](ERD.md), 서비스 간 계약은 [src/shared](../src/shared/README.md)에 있다.

## 준비

- Docker Desktop(Docker Engine 25 이상, Compose v2)
- Docker에 할당한 메모리. 컨테이너 묶음 하나가 가만히 있어도 약 3.4GB를 쓴다(Airflow 컨테이너 넷 약 1.7GB, Elasticsearch 약 1.0GB). worktree를 늘리면 그만큼 곱해진다.

## 처음 실행

```sh
cp .env.example .env
```

`.env`의 아래 값을 채운다. 비밀값은 `.env`에만 둔다.

| 키 | 만드는 명령 |
|---|---|
| `DJANGO_SECRET_KEY`, `INTERNAL_API_KEY`, `REALTIME_TICKET_SECRET`, `POSTGRES_PASSWORD`, `AIRFLOW_JWT_SECRET` | 키마다 `openssl rand -hex 32` |
| `AIRFLOW_FERNET_KEY` | `openssl rand -base64 32 \| tr '+/' '-_'` |
| `MATTERMOST_WEBHOOK_URL` | Mattermost에서 만든 수신 웹훅 주소. 팀 연락 DM에 쓴다. 없으면 연락 발송이 503이다 |
| `MATTERMOST_SLASH_TOKEN` | Mattermost 슬래시 커맨드 등록 시 발급되는 토큰. 여러 개면 쉼표로 잇는다. 없으면 가입·재설정 코드 발급과 콜백이 503이다. 설정 절차는 [MATTERMOST_AUTH.md](MATTERMOST_AUTH.md)에 있다 |
| `MATTERMOST_SLASH_COMMAND` | 화면에 안내할 슬래시 커맨드 이름. 비우면 `/inryeokssamuso`를 쓴다 |
| `GITHUB_TOKEN` | GitHub에서 만든 개인 토큰(PAT). 권한(scope)은 하나도 고르지 않는다. 없으면 GitHub 수집이 실패한다 |
| `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET` | GitHub의 Settings → Developer settings → OAuth Apps에서 만든 앱의 값. 없으면 GitHub 인증이 503이다 |
| `GITHUB_OAUTH_REDIRECT_URI` | 그 앱의 Authorization callback URL과 같은 값. 화면을 여는 주소 뒤에 `/github/connected`를 붙인다(예: `http://localhost:8000/github/connected`). 포트가 다르면 인증이 끝나지 않는다 |
| `GITHUB_TOKEN_ENCRYPTION_KEY` | `openssl rand -base64 32 \| tr '+/' '-_'` |

`POSTGRES_PASSWORD`는 접속 주소에 들어가므로 `@`, `:`, `/` 같은 기호를 넣지 않는다.

```sh
docker compose up -d --build
docker compose ps
```

## 접속 주소

| 대상 | 주소 |
|---|---|
| 화면 | `http://localhost:8000/` |
| API | `http://localhost:8000/api/v1/` |
| 실시간 서버 | `http://localhost:8000/realtime/` |
| Airflow | `http://localhost:8090/` |
| PostgreSQL | `127.0.0.1:15432` |
| Elasticsearch | `http://localhost:9200/` |

- 모든 포트는 내 컴퓨터에서만 열린다.
- 화면에서 API를 부를 때는 `/api/v1/...`처럼 경로만 쓴다.
- Colyseus 클라이언트의 접속 주소는 `${location.origin}/realtime`이다.
- `/internal/`은 화면 주소로 열리지 않는다.

## 컨테이너가 받는 환경 변수

| 변수 | api | realtime | airflow |
|---|---|---|---|
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | O | | O |
| `ELASTICSEARCH_URL` | O | | O |
| `INTERNAL_API_KEY` | O | O | |
| `REALTIME_TICKET_SECRET` | O | O | |
| `AIRFLOW_API_URL` | O | | |
| `ACTIVITY_LOG_DIR` | O | | O |
| `MATTERMOST_WEBHOOK_URL` | O | | |
| `MATTERMOST_SLASH_TOKEN`, `MATTERMOST_SLASH_COMMAND` | O | | |
| `GITHUB_TOKEN` | O | | O |
| `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, `GITHUB_OAUTH_REDIRECT_URI`, `GITHUB_TOKEN_ENCRYPTION_KEY` | O | | |
| `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `OPENAI_API_KEY` | O | | O |
| `SELF_HARM_THRESHOLD` | O | | |
| `BACKUP_S3_ENDPOINT`, `BACKUP_S3_REGION`, `BACKUP_S3_BUCKET`, `BACKUP_S3_ACCESS_KEY`, `BACKUP_S3_SECRET_KEY` | | | O |
| `DJANGO_INTERNAL_URL` | | O | |

`airflow` 열은 Airflow 컨테이너 모두가 받는다.

새 변수가 필요하면 `.env.example`과 `docker-compose.yml`의 해당 서비스에 함께 넣는다.

## 코드를 고친 뒤

| 바꾼 것 | 할 일 |
|---|---|
| Python, Vue, TypeScript 소스, DAG | 없음. 저장하면 반영된다 |
| `src/shared/config`의 JSON | 화면과 실시간 서버는 저장하면 반영된다. API는 `docker compose restart api`. 화면에 `설정 값이 없습니다`가 뜨면 `docker compose restart client` |
| `package.json`, `requirements.txt` | `docker compose up -d --build -V` |
| `infra/nginx/default.conf` | `docker compose restart nginx` |
| `.env`, `docker-compose.yml` | `docker compose up -d` |
| `infra/postgres/init` | `docker compose down -v` 뒤 다시 실행. 데이터가 모두 지워진다 |

`package.json`을 바꿀 때는 잠금 파일(`pnpm-lock.yaml`)도 함께 고친다.

```sh
cd src/client
pnpm install --lockfile-only
```

## 마이그레이션

`up`을 할 때마다 `migrate` 컨테이너가 한 번 실행되고 꺼진다. 실패하면 api와 Airflow 컨테이너가 뜨지 않는다.

```sh
docker compose exec api python manage.py makemigrations --no-header
docker compose run --rm migrate
docker compose logs migrate
```

- `--no-header`는 생성 파일의 머리 주석을 뺀다.
- 만든 파일은 내 폴더의 `src/api/<앱>/migrations/`에 생긴다. 코드와 함께 커밋한다.
- 적용된 마이그레이션이 다른 브랜치로 옮기면 사라질 수 있다. 구조가 꼬이면 `docker compose down -v`로 지우고 다시 띄운다.

## 시험 데이터

추천과 Agent를 개발할 때 쓰는 시험용 교육생과 모집글이다. 실제 테이블에 넣기 때문에 실제 데이터가 들어와도 읽는 쪽 코드를 바꾸지 않아도 된다.

```sh
docker compose exec api python manage.py seed_test_data
docker compose exec api python manage.py seed_test_data --bulk 1000
docker compose exec api python manage.py seed_test_data --clear
```

- 교육생 20명의 프로필, 프로젝트, 보유 기술과 모집글 8건을 넣는다. 여러 번 실행해도 같은 결과다.
- 기술 이름은 기술 마이그레이션이 채운 목록에 있어야 한다. 없는 이름이 있으면 명령이 멈춘다.
- 모집글의 종류는 개발 관련 공모전에 연결되면 `CONTEST`나 `HACKATHON`, 연결이 없으면 `PROJECT`다. 공모전 연결은 개발 관련 공모전이 있을 때만 된다.
- 시험 계정은 닉네임이 `seed_`로 시작하고 로그인할 수 없다. `--clear`는 이 계정과 딸린 데이터만 지운다.
- `DJANGO_DEBUG=true`가 아니면 실행을 거부한다. 운영 환경에서는 쓰지 않는다.
- 시험 데이터는 각자 로컬 DB에만 둔다. 내용은 `src/api/profiles/seed_data.py`에서 고친다.
- 검색에 반영하려면 `student_index_sync`, `recruitment_post_index_sync`가 돈 뒤여야 한다.
- `--bulk N`은 닉네임이 `seed_bulk_`로 시작하는 교육생 N명과 모집글 N건을 넣는다. 다시 실행하면 이전 대량 데이터를 지우고 새로 넣는다.
- 대량 데이터는 색인할 때 모두 새로 임베딩하므로 `OPENAI_API_KEY`가 있으면 그만큼 API 비용이 든다.

## 통합 테스트

`tests/`는 떠 있는 서버를 호출해 게시판 3개의 조회와, DB와 검색 색인의 문서 수가 같은지를 확인한다.

준비:

```sh
ELASTICSEARCH_URL=http://localhost:9200 sh infra/elasticsearch/create-indices.sh
docker compose exec api python manage.py seed_test_data --bulk 1000
```

- `.env`에서 `ES_PUBLISH_PORT`를 바꿨으면 위 주소의 포트도 바꾼다.
- 공모전 데이터가 있어야 한다.
- `contest_index_sync`, `student_index_sync`, `recruitment_post_index_sync`를 켜 두고 색인이 끝난 뒤 실행한다. 끝나기 전에는 문서 수 확인이 실패한다.

실행:

```sh
docker compose exec api python -m unittest discover -s /app/tests -v
```

API를 직접 호출할 때는 접속 토큰을 발급해 쿠키로 보낸다.

```sh
TOKEN=$(docker compose exec -T api python manage.py issue_dev_token seed_bulk_0001)
curl -b "access_token=$TOKEN" http://localhost:8000/api/v1/students
```

- 토큰은 5분 뒤 만료된다. 그 계정으로 새로 로그인하면 바로 무효가 된다.
- `issue_dev_token`은 어떤 계정의 토큰이든 만든다. `DJANGO_DEBUG=true`가 아니면 실행을 거부한다.

## 새 worktree에서 시작하기

worktree마다 컨테이너 묶음과 데이터를 따로 쓴다.

```sh
git worktree add ../inryeokssamuso-<작업> -b <브랜치> dev
cd ../inryeokssamuso-<작업>
cp ../inryeokssamuso/.env .env
```

`.env`에서 겹치지 않게 바꾼다.

| 키 | 기본값 |
|---|---|
| `NGINX_PUBLISH_PORT` | 8000 |
| `POSTGRES_PUBLISH_PORT` | 15432 |
| `ES_PUBLISH_PORT` | 9200 |
| `AIRFLOW_PUBLISH_PORT` | 8090 |

- 묶음 이름은 폴더 이름을 따른다. 폴더 이름이 같은 worktree가 있으면 `COMPOSE_PROJECT_NAME`을 다르게 넣는다.
- 안 쓰는 묶음은 `docker compose stop`으로 멈춘다. `down -v`는 그 worktree의 데이터를 지운다.
- 데이터가 비어 있으므로 시험 데이터를 다시 만든다.

## 끝난 worktree 정리하기

PR이 `dev`에 merge된 뒤 정리한다. 컨테이너는 그 worktree 폴더에서 내린다.

```sh
cd ../inryeokssamuso-<작업>
git status --short
docker compose down
cd ../inryeokssamuso
git fetch origin --prune
git merge --ff-only origin/dev
git worktree remove ../inryeokssamuso-<작업>
git branch -d <브랜치>
```

- `git status --short`에 나오는 것이 있으면 멈추고 먼저 커밋하거나 옮긴다.
- `git worktree remove`는 `.env`처럼 Git이 무시하는 파일까지 함께 지운다. 남길 것은 먼저 옮긴다.
- `docker compose down`은 DB 데이터(볼륨)를 남긴다.

## 경로 소유 규칙

자기 기능 폴더는 자유롭게 고친다.

- `src/api/<앱>/`의 `services`, `selectors`, `views`, `urls`
- `src/client/src/features/<기능>/`, `src/client/src/game/`
- `src/realtime/src/features/<기능>/`
- `src/pipeline/`의 로직 패키지와 `dags/` 안의 자기 파일

아래는 고치기 전에 팀에 알리고, 작은 PR로 먼저 합친다.

- `docker-compose.yml`, `.env.example`, `infra/`
- `src/shared/`
- `src/api/config/`, `src/api/common/`
- 모델과 마이그레이션. 같은 앱의 마이그레이션을 두 브랜치에서 만들면 번호가 겹친다.
- `src/client/src/`의 `main.ts`, `router.ts`, `App.vue`, `shared/`
- `package.json`, 잠금 파일, `requirements.txt`

## 코드 작성 규칙

### API (Django)

- 로직은 `services`, 조회는 `selectors`, `views`는 HTTP 처리만 한다.
- 응답은 `common.responses`의 `success`, `failure`를 쓴다.
- 명세의 오류 코드는 `common.exceptions.ApiError(code, message, status_code)`를 던진다.
- 경로는 앱의 `urls.py`에 `api/v1/` 뒷부분만 적는다. 내부 API는 `metaverse/internal_urls.py`에 적는다.
- 로그인 인증은 `access_token` 쿠키로 한다(`accounts/authentication.py`). 모든 API는 기본이 로그인 필수라 쿠키가 없거나 만료되면 `401`이다. 로그인 없이 여는 API에만 `AllowAny`를 적는다.

### 삭제

- soft delete 모델의 `delete()`는 행을 남기고 `deleted_at`만 채운다. 여러 행 삭제도 같다.
- `objects`는 지운 행을 빼고, `all_objects`는 포함한다.
- 조인 조건, 정방향 FK, 역방향 1:1에는 지운 행이 섞인다. 조회에 조건을 직접 넣는다.
- UNIQUE 컬럼은 지운 행과도 겹칠 수 없다. 중복 확인은 `all_objects`로 한다.
- `updated_at`은 `save()`가 채운다. `QuerySet.update()`와 SQL은 직접 넣는다. 검색 동기화가 이 값을 본다.

### 화면 (Vue)

- 화면 주소는 `features/<기능>/routes.ts`에서 경로 목록을 기본 내보내기 한다. `router.ts`는 고치지 않는다.
- API 호출은 `shared/api/request.ts`의 `request`를 쓴다.
- 계약 타입은 `@shared/types/contracts`에서 가져온다.

### 실시간 (Colyseus)

- DB에 직접 쓰지 않는다. `shared/djangoClient.ts`의 `callDjango`로 내부 API를 부른다.
- 설정값은 `src/shared/config/realtime.json`에서 읽는다.

### 파이프라인 (Airflow)

- `dags/`에는 순서만 적고 로직은 패키지에 둔다.
- Airflow는 구성 요소마다 컨테이너가 다르다(D400). `airflow`가 화면과 API, `airflow-scheduler`가 작업 실행, `airflow-dag-processor`가 DAG 읽기, `airflow-triggerer`가 지연 작업을 맡는다. 오류로 죽으면 그 컨테이너만 다시 뜬다.
- 작업이 돌지 않으면 `docker compose ps`에서 `unhealthy`인 컨테이너를 찾고 `docker compose logs <서비스>`를 본다.
- 새 DAG는 꺼진 상태로 생긴다. Airflow 화면이나 아래 명령으로 켜야 실행된다. 수동 실행 요청도 켜져 있어야 돈다.

```sh
docker compose exec airflow airflow dags unpause <dag_id>
```

### 활동 로그

- 기록은 `activity.services`의 `record_login`, `record_view`, `record_search`로만 한다. 뷰에서 부른다. Agent가 같은 조회 함수를 써도 기록하지 않기 위해서다.
- api가 `ACTIVITY_LOG_DIR`에 1분마다 새 파일(`20261222T0530.jsonl`, UTC)로 적고, `activity_log_load` DAG가 30분마다 테이블로 옮긴 뒤 파일을 지운다. 옮기지 못한 파일도 7일이 지나면 지운다. 한 줄의 형식은 `src/shared/schemas/activity-log.json`이다.
- 값이 비어 있으면 적지 않는다. 테스트는 이 상태로 돈다.
- 이 폴더는 api와 Airflow가 함께 쓰는 볼륨 `activity-log`다. 처음 받으면 `docker compose up -d --build`로 이미지를 다시 만든다.

### 프로필 사진

- 파일은 api와 Nginx가 함께 쓰는 볼륨 `profile-photos`에 있다. 처음 받으면 `docker compose up -d --build`로 이미지를 다시 만든다.
- 사진을 쓰고 지우는 일은 `profiles.photos`로만 한다. 트랜잭션보다 먼저 쓰고, 실패하면 지운다(D583).
- 테스트는 `PROFILE_PHOTO_DIR`을 임시 폴더로 바꿔 돌린다.

### 검색 (Elasticsearch)

- 노드가 하나라 인덱스 복제본(replica)은 0으로 만든다.
- 한국어 분석기 `nori`가 설치돼 있다.

## 확인 명령

```sh
docker compose ps
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/realtime/health
curl http://localhost:9200/_cluster/health
curl http://localhost:8090/api/v2/monitor/health
docker compose exec api python manage.py check
docker compose exec client pnpm typecheck
docker compose exec realtime pnpm typecheck
docker compose exec realtime pnpm test
```

계약 타입 생성은 [src/shared](../src/shared/README.md)를 본다.
