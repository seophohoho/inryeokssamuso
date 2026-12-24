# Mattermost 슬래시 커맨드 인증

회원가입과 비밀번호 재설정은 서버가 먼저 DM을 보내지 않고, 사용자가 SSAFY Mattermost에서 슬래시 커맨드를 직접 입력해 본인 계정을 확인한다(D461~D463). 팀 연락 DM(M07)은 기존 수신 웹훅(`MATTERMOST_WEBHOOK_URL`)을 그대로 쓴다.

## 1. SSAFY Mattermost에서 슬래시 커맨드 만들기

슬래시 커맨드는 만든 팀(예: `16기 공지`) 안에서만 동작하고, 토큰도 커맨드마다 따로 나온다. 기수마다 그 기수가 모두 들어 있는 팀에서 아래 순서를 한 번씩 한다(D551).

1. SSAFY Mattermost 왼쪽 위 메뉴 → **통합(Integrations)** → **슬래시 커맨드(Slash Commands)** → **슬래시 커맨드 추가(Add Slash Command)**를 연다.
2. 아래 값을 채워 저장한다.

| 항목 | 입력 값 | 비고 |
|---|---|---|
| Title | `인력싸무소 인증` | 자유롭게 적어도 된다 |
| Description | `인력싸무소 회원가입·비밀번호 재설정 본인 인증` | 선택 |
| Command Trigger Word | `inryeokssamuso` | `/` 없이 적는다. 바꾸면 `.env`의 `MATTERMOST_SLASH_COMMAND`도 함께 바꾼다 |
| Request URL | `https://<운영 도메인>/api/v1/auth/mattermost/slash` | 아래 2절 참고 |
| Request Method | `POST` | 반드시 `POST` |
| Response Username | 비워 둠 | 선택 |
| Autocomplete | 켜기 권장 | 힌트에 `<6자리 인증 코드>`를 적어 두면 편하다 |

3. 저장 직후 화면에 나오는 **Token** 문자열을 복사해 서버 `.env`에 넣는다.

```env
MATTERMOST_SLASH_TOKEN=<Mattermost가 발급한 토큰>
MATTERMOST_SLASH_COMMAND=/inryeokssamuso
```

   팀이 여러 개면 토큰을 쉼표로 이어 적는다. 하나라도 맞으면 통과한다. Command Trigger Word는 모든 팀에서 같게 한다. 같은 SSAFY Mattermost 서버에서 나온 토큰만 넣는다. 다른 서버의 토큰을 넣으면 아이디가 같은 남이 비밀번호를 바꿀 수 있다.

```env
MATTERMOST_SLASH_TOKEN=<16기 공지 토큰>,<17기 공지 토큰>
```

4. `.env`를 바꾼 뒤 `api` 컨테이너를 다시 올린다.
   - 로컬 개발: `docker compose up -d api`
   - 운영 배포: `sh scripts/deploy/deploy.sh <IMAGE_TAG>` 또는 `docker compose -f docker-compose.prod.yml up -d api`

## 2. Request URL에 넣을 주소

Mattermost 서버가 인터넷을 통해 우리 백엔드로 `POST` 요청을 보내야 하므로 `localhost`는 쓸 수 없다.

- **운영 서버**: 배포한 본인 서버의 HTTPS 주소
  ```text
  https://<DOMAIN>/api/v1/auth/mattermost/slash
  ```
  Nginx(`web` 컨테이너)가 `/api/` 경로를 그대로 Django `api` 컨테이너로 넘긴다.

- **로컬에서 실제 SSAFY Mattermost와 연동 테스트할 때**:
  1. `cloudflared tunnel --url http://localhost:8000` 또는 `ngrok http 8000`으로 임시 HTTPS 주소를 연다.
  2. 열린 호스트 이름을 `.env`의 `DJANGO_ALLOWED_HOSTS`에 추가하고 `docker compose up -d api`를 실행한다.
  3. Mattermost 슬래시 커맨드의 **Request URL**을 `https://<임시 터널 호스트>/api/v1/auth/mattermost/slash`로 임시 지정한다.

- **Mattermost 없이 로컬에서만 동작을 확인할 때**:
  가입 또는 비밀번호 재설정 화면에서 6자리 코드를 발급받은 뒤, 터미널에서 콜백을 직접 호출한다.
  ```sh
  curl -X POST http://localhost:8000/api/v1/auth/mattermost/slash \
    -d "token=<.env의 MATTERMOST_SLASH_TOKEN 중 하나>&user_id=testmmid01&user_name=kim_backend&text=<화면에 뜬 6자리 코드>"
  ```

## 3. 사용자가 앞으로 취해야 하는 행동

### 회원가입

1. 인력싸무소 회원가입 화면에서 **`인증 코드 발급`** 버튼을 누른다. (Mattermost 아이디는 직접 입력하지 않는다.)
2. 화면에 표시된 명령어(예: `/inryeokssamuso 482913`) 옆의 **`복사`** 버튼을 누른다. 코드는 발급 후 **5분** 동안 유효하다.
3. SSAFY Mattermost의 **`16기 공지`** 팀으로 이동해 아무 채널에나 붙여넣고 전송한다. 슬래시 커맨드를 등록하지 않은 팀에서는 동작하지 않는다.
   - `/inryeokssamuso 482913`, `/inryeokssamuso 482-913`, `/inryeokssamuso 인증 482913` 모두 인정한다.
   - 응답은 `ephemeral`(본인에게만 보임)이라 공개 채널에서 입력해도 다른 사람에게 보이지 않는다.
4. Mattermost에 `@본인아이디 계정의 회원가입 인증이 완료되었습니다.` 안내가 뜨면 인력싸무소 화면으로 돌아온다.
5. 웹 화면이 자동으로 **`@본인아이디 인증 완료`** 상태로 바뀐다(2초 간격 자동 확인, 인증 완료 후 **10분** 유지). **`다음`** 버튼이 켜지면 눌러 계정 정보 단계로 넘어간다.
6. 사용할 **아이디**, **비밀번호(확인)**를 입력하고 **개인정보 수집·이용 동의**에 체크한 뒤 **`가입하기`**를 누르면 가입과 로그인이 끝난다.

### 비밀번호 재설정

1. 비밀번호 재설정 화면에서 **`인증 코드 발급`** 버튼을 누른다.
2. 화면에 표시된 명령어(예: `/inryeokssamuso 105772`)를 복사해 SSAFY Mattermost의 `16기 공지` 팀에서 아무 채널에나 붙여넣고 전송한다.
3. 인증이 완료되면 웹 화면이 자동으로 새 비밀번호 입력 단계로 넘어간다.
4. **새 비밀번호**와 확인을 입력하고 **`비밀번호 바꾸기`**를 누른다. 변경과 함께 기존 로그인 세션은 모두 만료된다.

### 예외 상황 안내

- **이미 가입한 계정으로 회원가입 코드를 입력한 경우**: Mattermost에 이미 가입된 계정이라는 안내가 뜨고 웹 인증은 완료되지 않는다.
- **가입하지 않은 계정으로 비밀번호 재설정 코드를 입력한 경우**: Mattermost에 가입된 계정이 없다는 안내가 뜨고 웹 인증은 완료되지 않는다.
- **5분 안에 입력하지 못해 만료된 경우**: 웹 화면에 만료 안내가 뜨며, **`새 코드 발급`**을 눌러 다시 진행하면 된다.
- **인증 후 10분이 지나 가입하기를 누른 경우**: 인증 단계로 돌아가 만료 안내가 뜬다. 새 코드로 인증하면 입력하던 내용으로 이어서 가입할 수 있다.
