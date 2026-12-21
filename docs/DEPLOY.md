# 배포

배포 서버는 아직 없다(D86). 이 문서의 절차는 로컬에서 운영 모드로 띄워 확인한 것과, 서버가 생기면 해야 할 것을 나눠 적는다.

## 흐름

저장소는 GitHub로 옮겼지만 CI/CD(검사, 이미지 빌드, 자동 배포)는 아직 없다(D97). 지금 있는 GitHub Actions는 GitLab 미러링뿐이라 손으로 배포한다.

1. 내 컴퓨터에서 이미지 5개(api, realtime, airflow, web, elasticsearch)를 빌드해 Docker Hub의 한 저장소에 올린다(D84). 태그는 `<서비스>-<IMAGE_TAG>`다.

```
DOCKERHUB_REPO=계정/저장소 IMAGE_TAG=$(git rev-parse --short HEAD) sh scripts/deploy/build-images.sh push
```

2. 서버의 배포 디렉터리에 아래 세 가지를 복사한다. 바뀐 것이 있을 때만 한다.

```
scp docker-compose.prod.yml 사용자@서버:배포경로/
scp scripts/deploy/*.sh 사용자@서버:배포경로/scripts/deploy/
scp -r infra/postgres/init 사용자@서버:배포경로/infra/postgres/
```

3. 서버에서 `sh scripts/deploy/deploy.sh <IMAGE_TAG>`를 실행한다. 컨테이너를 띄운 뒤 DAG를 다시 읽고 등록된 DAG를 모두 켠다(D399). 일부러 꺼 둔 DAG도 다시 켜진다.

자동 검사가 없으므로 올리기 전에 검사 명령(api의 `manage.py check`, client와 realtime의 `pnpm typecheck`)을 직접 돌린다.

AGENTS.md는 `master`로 push하거나 MR을 보내지 말라고 한다. 자동 배포(D83)는 이 규칙과 부딪히므로 CI/CD를 만들 때 함께 정한다.

## 구성

- 밖으로 여는 포트는 `web`(nginx)의 80과 443뿐이다.
- Postgres, Elasticsearch, Airflow는 서버의 `127.0.0.1`에만 열린다(D88). 보려면 SSH 터널을 쓴다.
- Elasticsearch 보안(D76)과 Airflow 로그인(D81)은 꺼져 있다. 포트를 밖에 열면 누구나 읽고 쓴다.
- `api`는 gunicorn sync 워커, timeout 30초다(D89). 워커 수는 `GUNICORN_WORKERS`로 정한다.
- `migrate`는 일회용 컨테이너다. 마이그레이션과 `collectstatic`을 실행하고 끝난다. `api`와 Airflow 컨테이너는 이것이 끝난 뒤에 뜬다.
- Airflow는 구성 요소마다 컨테이너가 다르다(D400). `airflow`(api-server), `airflow-scheduler`, `airflow-dag-processor`, `airflow-triggerer`가 계속 떠 있고, `airflow-init`은 Airflow DB를 준비하고 끝난다. 하나가 죽으면 그 컨테이너만 다시 뜬다.
- `certbot`은 12시간마다 갱신을 시도한다. `web`은 6시간마다 인증서를 다시 고르고 reload한다.

## 서버 준비 (서버가 생긴 뒤)

1. Docker와 Docker Compose를 설치한다.
2. Elasticsearch를 위해 `sudo sysctl -w vm.max_map_count=262144`를 하고 `/etc/sysctl.conf`에도 적는다.
3. 배포 디렉터리를 만들고 `.env`를 둔다. 키 이름은 `.env.example`에 있다. 운영에서 채울 키:
   - `DOMAIN`, `CERTBOT_EMAIL`
   - `DOCKERHUB_REPO`
   - `GUNICORN_WORKERS`
   - `POSTGRES_PASSWORD`, `DJANGO_SECRET_KEY`, `INTERNAL_API_KEY`, `REALTIME_TICKET_SECRET`, `AIRFLOW_FERNET_KEY`, `AIRFLOW_JWT_SECRET`
   - `GITHUB_TOKEN`, `MATTERMOST_WEBHOOK_URL`, `MATTERMOST_SLASH_TOKEN`, `MATTERMOST_SLASH_COMMAND`
   - `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`, `GITHUB_OAUTH_REDIRECT_URI`, `GITHUB_TOKEN_ENCRYPTION_KEY`. 운영용 OAuth App을 따로 만들고 callback URL은 `https://<DOMAIN>/github/connected`로 한다
   - `IMAGE_TAG`는 `deploy.sh`가 쓴다. 비워 둬도 된다.
4. 서버에서 `docker login`을 한다. 읽기 전용 Docker Hub 토큰을 쓴다.
5. 도메인의 A 레코드가 서버를 가리키게 하고, 방화벽에서 80과 443을 연다.
6. SSAFY Mattermost에 슬래시 커맨드를 등록하고 발급된 토큰을 `MATTERMOST_SLASH_TOKEN`에 채운다. 절차와 콜백 주소는 [MATTERMOST_AUTH.md](MATTERMOST_AUTH.md)에 있다.

## 첫 인증서 발급

처음에는 인증서가 없어서 `web`이 자체 서명 인증서로 뜬다. 이 상태에서 발급한다.

1. `sh scripts/deploy/deploy.sh <태그>`로 스택을 띄운다.
2. 시험 삼아 `CERTBOT_STAGING=1 sh scripts/deploy/init-cert.sh`를 먼저 돌린다. 스테이징(staging — 발급 한도가 느슨한 연습 서버) 인증서는 브라우저가 믿지 않는다.
3. 성공하면 `live` 인증서를 정리해야 한다. 스테이징이 `live`에 남기 때문에, 서버에서 `letsencrypt` 볼륨을 직접 확인하고 지운 뒤 `sh scripts/deploy/init-cert.sh`로 진짜를 받는다.
4. 스크립트는 발급 뒤 `select-ssl.sh`를 실행하고 nginx를 reload한다.

한도: 같은 도메인은 주당 5회까지 발급된다. 연습은 스테이징으로 한다.

## 이미지 올리기

이미지를 올리는 컴퓨터에서 `docker login`을 먼저 한다. 쓰기 권한이 있는 Docker Hub 토큰을 쓴다. 저장소는 비공개 1개다.

## 관리 화면 접근 (SSH 터널)

```
ssh -N -L 9200:127.0.0.1:9200 -L 8090:127.0.0.1:8090 -L 15432:127.0.0.1:15432 사용자@서버
```

- Elasticsearch: http://localhost:9200
- Airflow: http://localhost:8090
- Postgres: localhost:15432

## ES 인덱스 만들기

배포 직후 한 번 실행한다. 이미 있으면 건너뛴다.

```
ELASTICSEARCH_URL=http://localhost:9200 sh infra/elasticsearch/create-indices.sh
```

SSH 터널을 연 상태에서 실행한다. 인덱스 정의는 [SEARCH.md](SEARCH.md)에 있다.

## 롤백

이전에 성공한 태그로 다시 배포한다.

```
sh scripts/deploy/deploy.sh <이전 태그>
```

DB 마이그레이션은 되돌려지지 않는다. 마이그레이션이 든 배포를 되돌리려면 먼저 코드가 이전 스키마와 호환되는지 확인한다.

## 쿠키

운영(`DJANGO_DEBUG=false`)에서 Django의 CSRF와 세션 쿠키에는 `Secure`가 붙는다. 토큰 쿠키(D33)의 `secure`는 `AUTH_COOKIE_SECURE` 설정을 따른다. 운영 모드에서 토큰 쿠키를 확인한 기록은 아직 없다.

## 로컬에서 운영 모드 확인

```
DOCKERHUB_REPO=local/insa IMAGE_TAG=local sh scripts/deploy/build-images.sh
docker compose --env-file 임시.env -p insaprod -f docker-compose.prod.yml up -d
```

`임시.env`에 `DOMAIN=localhost`, `HTTP_PUBLISH_PORT=8080`, `HTTPS_PUBLISH_PORT=8443`과 비밀값 6개를 임의로 채운다. 실제 `.env`는 건드리지 않는다. 확인이 끝나면 `docker compose -p insaprod -f docker-compose.prod.yml down -v`로 이 프로젝트의 볼륨까지 정리한다.

## 확인된 것과 아닌 것

2026-12-15 로컬에서 운영 모드로 확인한 것:

- 이미지 5개 빌드.
- 전체 스택 기동, healthy.
- HTTPS 화면, SPA 새로고침 경로.
- `/api/v1/health`, `/realtime/health`.
- 웹소켓 업그레이드 101.
- `/internal/` 404.
- `/admin/` 정적 파일(CSS) 200.
- http에서 https로 301.
- Django CSRF 쿠키에 `Secure`.
- 인증서 선택: 처음에는 자체 서명, `live` 인증서가 생기면 그것으로 전환.
- ES, Airflow, Postgres는 `127.0.0.1`에만 열림(같은 망의 다른 IP로 접속 거부).
- gunicorn 실행 인자: sync, 워커 2, timeout 30.
- ES nori 플러그인, Airflow 토큰과 DAG 목록.

2026-12-20 로컬에서 운영 모드로 확인한 것(D399·D400):

- Airflow 컨테이너 넷이 healthy.
- 배포 스크립트의 DAG 다시 읽기와 모두 켜기. 이미 켜져 있어도 오류 없이 끝남.
- 켠 뒤 `healthcheck` DAG 실행 성공, 작업 로그를 Airflow 화면 API로 읽음.

확인하지 못한 것:

- CI/CD 전체. 아직 만들지 않았다(D97).
- Docker Hub에 push.
- SSH 배포.
- 실제 Let's Encrypt 발급과 갱신(도메인과 서버 필요).
- 80과 443이 아닌 포트에서의 리다이렉트. 리다이렉트는 `https://$host$request_uri`라서 포트를 버린다. 운영은 표준 포트라 문제없다.
- 오래된 태그 이미지 정리. `docker image prune -f`는 태그 없는 이미지만 지운다.
