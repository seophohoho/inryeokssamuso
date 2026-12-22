# 알림 설정 가이드

모니터링과 텔레그램 알림을 켜기 전에 운영자가 한 번만 하는 일이다. 위에서부터 차례로 따라 한다.

| 순서 | 하는 일 | 어디서 | 언제 |
|---|---|---|---|
| 1 | 텔레그램 봇 만들기 | 휴대폰이나 PC의 텔레그램 | `dev → main` PR을 merge하기 **전** |
| 2 | 서버 `.env`에 값 3개 넣기 | 서버 터미널 | `dev → main` PR을 merge하기 **전** |
| 3 | UptimeRobot 등록 | 웹 브라우저 | 아무 때나 |
| 4 | 알림이 오는지 확인 | 서버 터미널 | 배포가 끝난 **뒤** |

2번을 빠뜨리고 merge하면 배포가 멈춘다. 이미 떠 있는 서비스는 그대로 돌고, 값을 넣은 뒤 다시 배포하면 된다.

## 1. 텔레그램 봇 만들기

봇(bot)은 자동으로 메시지를 보내는 계정이다.

1. 텔레그램을 열고 맨 위 검색창에 `@BotFather`를 입력한다.
2. 이름 옆에 파란 체크 표시가 있는 **BotFather**를 누른다. 비슷한 이름의 가짜 계정이 있으니 체크 표시를 꼭 본다.
3. 아래쪽 **시작(Start)** 버튼을 누른다.
4. 입력창에 아래를 치고 보낸다.

   ```
   /newbot
   ```

5. 봇의 **이름**을 묻는다. 메시지에 보일 이름이라 아무거나 된다. 예:

   ```
   인력싸무소 알림
   ```

6. 봇의 **아이디(username)** 를 묻는다. 영문, 숫자, 밑줄(`_`)만 쓰고 5~32자이며 반드시 `bot`으로 끝나야 한다. 예:

   ```
   my_insa_alert_bot
   ```

   이미 있는 아이디라고 나오면 다른 것으로 다시 보낸다.

7. 성공하면 답장에 `123456789:AAH...`처럼 생긴 긴 글자가 온다. 이것이 **토큰(token)**, 봇의 비밀번호다. 2번에서 쓴다.
8. 답장에 있는 `t.me/...` 링크를 눌러 **내 봇과의 대화방**을 연다.
9. **시작(Start)** 을 누르고, 입력창에 `안녕`을 쳐서 보낸다. 봇은 대답하지 않는다. 정상이다.

9번을 빠뜨리면 봇이 나에게 메시지를 보낼 수 없다.

> 토큰은 채팅방, GitHub, AI 대화에 붙이지 않는다. 새어 나갔으면 BotFather에게 `/token`을 보내 새로 만든다. 그다음은 아래 "토큰을 바꿀 때"를 따른다.

## 2. 서버 `.env`에 값 넣기

`.env`는 비밀번호를 모아 둔 서버 안의 파일이다. 넣을 값은 세 개다.

| 이름 | 뜻 | 얻는 방법 |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | 봇의 비밀번호 | 1번의 7에서 받은 것 |
| `TELEGRAM_CHAT_ID` | 메시지를 받을 대화방 번호 | 아래 2-3에서 찾는다 |
| `GRAFANA_DB_PASSWORD` | 모니터링 화면이 DB를 읽을 때 쓰는 비밀번호 | 아래 2-5가 자동으로 만든다 |

2-2부터 2-5까지는 **같은 터미널 창에서 이어서** 한다. 창을 닫으면 2-2부터 다시 한다.

### 2-1. 서버에 접속한다

내 컴퓨터의 터미널에 친다. `<...>`는 내 값으로 바꾼다.

```
ssh -i ~/.ssh/<서버 키 파일> ubuntu@<서버 고정 IP>
```

줄 맨 앞이 `ubuntu@...`로 바뀌면 접속된 것이다.

### 2-2. 토큰을 입력한다

아래를 복사해 붙여 넣고 Enter를 누른다.

```
read -rsp "봇 토큰: " TOKEN; echo
```

`봇 토큰:`이 나오면 토큰을 붙여 넣고 Enter를 누른다. **화면에 아무것도 안 보이는 것이 정상이다.**

토큰이 맞는지 본다.

```
curl -s "https://api.telegram.org/bot$TOKEN/getMe"; echo
```

- `{"ok":true,...`가 나오면 맞다.
- `{"ok":false,"error_code":401,...`이나 `404`가 나오면 토큰을 잘못 붙였다. 2-2를 다시 한다.

### 2-3. 대화방 번호를 찾는다

```
CHAT=$(curl -s "https://api.telegram.org/bot$TOKEN/getUpdates" | grep -o '"chat":{"id":-\?[0-9]*' | tail -1 | cut -d: -f3); echo "대화방 번호: $CHAT"
```

- `대화방 번호: 123456789`처럼 숫자가 나오면 된다.
- 숫자가 비어 있으면 텔레그램에서 내 봇에게 `안녕`을 다시 보내고 같은 명령을 한 번 더 친다. 텔레그램은 받은 메시지를 24시간까지만 보관한다.

### 2-4. 시험 메시지를 보낸다

```
curl -s "https://api.telegram.org/bot$TOKEN/sendMessage" --data-urlencode "chat_id=$CHAT" --data-urlencode "text=알림 시험입니다"; echo
```

휴대폰에 "알림 시험입니다"가 오면 성공이다. 오지 않으면 다음으로 넘어가지 않는다.

### 2-5. `.env`에 저장한다

먼저 이미 들어 있는지 본다.

```
sudo -u deployer grep -cE '^(TELEGRAM_BOT_TOKEN|TELEGRAM_CHAT_ID|GRAFANA_DB_PASSWORD)=' /srv/insa/.env
```

- `0`이 나오면 바로 아래 저장 명령을 친다.
- `0`이 아니면 옛 값을 지우고 저장 명령을 친다.

  ```
  sudo -u deployer sed -i -E '/^(TELEGRAM_BOT_TOKEN|TELEGRAM_CHAT_ID|GRAFANA_DB_PASSWORD)=/d' /srv/insa/.env
  ```

저장 명령:

```
printf '\nTELEGRAM_BOT_TOKEN=%s\nTELEGRAM_CHAT_ID=%s\nGRAFANA_DB_PASSWORD=%s\n' "$TOKEN" "$CHAT" "$(openssl rand -hex 32)" | sudo -u deployer tee -a /srv/insa/.env > /dev/null
```

아무것도 안 나오는 것이 정상이다.

### 2-6. 잘 들어갔는지 확인한다

값의 앞 네 글자만 보여 준다.

```
sudo -u deployer grep -E '^(TELEGRAM_BOT_TOKEN|TELEGRAM_CHAT_ID|GRAFANA_DB_PASSWORD)=' /srv/insa/.env | sed -E 's/=(.{4}).*/=\1.../'
```

아래처럼 **세 줄 모두 `=` 뒤에 글자가 있으면** 끝이다.

```
TELEGRAM_BOT_TOKEN=1234...
TELEGRAM_CHAT_ID=9876...
GRAFANA_DB_PASSWORD=b054...
```

터미널에 남은 토큰을 지운다.

```
unset TOKEN CHAT
```

바뀐 `.env`는 비밀번호 관리자에 따로 보관한다. Git과 DB 백업에는 들어가지 않는다.

## 3. UptimeRobot 등록

서버가 통째로 죽으면 서버 안의 알림 도구도 함께 죽는다. UptimeRobot은 바깥에서 5분마다 사이트에 접속해 보고, 안 되면 알려 준다. 무료로 50곳까지 등록할 수 있다.

### 3-1. 확인할 주소가 열리는지 본다

내 컴퓨터의 터미널에 친다. `<도메인>`은 서비스 주소다.

```
curl -I https://<도메인>/api/v1/health
```

첫 줄에 `200`이 있으면 된다.

### 3-2. 가입하고 등록한다

화면은 바뀔 수 있다. 버튼 이름은 2026-12-22의 공식 도움말 기준이다.

1. https://uptimerobot.com 에서 무료로 가입하고 로그인한다. 카드 정보를 요구하면 유료 플랜을 고른 것이니 무료(Free)로 돌아간다.
2. **+ Add New Monitor**를 누른다.
3. 종류는 **HTTP(s)** 를 고른다.
4. URL 칸에 아래를 넣는다.

   ```
   https://<도메인>/api/v1/health
   ```

5. **Friendly Name**은 URL로 자동으로 채워진다. `인력싸무소`로 바꾸면 알아보기 쉽다.
6. 알림 받을 곳에서 내 **이메일**을 체크한다. 체크하지 않으면 알림이 오지 않는다.
7. 확인 간격(interval)은 **5분**으로 둔다.
8. **Create monitor**를 누른다.

몇 분 뒤 상태가 **Up**으로 바뀌면 끝이다.

### 3-3. 알림을 시험한다

1. 방금 만든 모니터를 눌러 들어간다.
2. **Test Notification**을 누르고 이메일을 고른다.
3. 메일이 오는지 본다. 안 보이면 스팸함도 본다.

### 3-4. 텔레그램으로도 받기 (되면)

왼쪽 메뉴의 **Integrations**에서 **Telegram**을 찾는다.

- 누를 수 있으면 화면 안내대로 연결한다. 그다음 모니터의 알림 받을 곳에서 텔레그램도 체크한다.
- 잠겨 있거나 결제를 요구하면 무료 플랜에서 안 되는 것이다. 이메일로만 받는다. 메일 앱의 푸시 알림을 켜 두면 휴대폰으로 바로 온다.

무료 플랜에서 텔레그램이 되는지는 공식 문서로 확인하지 못했다.

## 4. 배포한 뒤 확인

`dev → main` PR을 merge하고 GitHub Actions의 `deploy`가 초록색이 된 다음에 한다.

상태를 확인하는 도구 하나를 잠깐 꺼서 알림을 일부러 울린다. **유저에게는 영향이 없다.**

1. 서버에 접속해 끈다.

   ```
   cd /srv/insa
   sudo -u deployer docker compose -f docker-compose.prod.yml stop blackbox
   ```

2. 3분쯤 기다린다. 텔레그램에 아래 같은 메시지가 두 개(API, 게임 서버) 온다.

   ```
   🔴 문제: 서비스 멈춤 (API)
   값을 읽지 못했습니다. 모니터링 도구가 멈췄는지 확인하세요.
   시작 12/22 16:48
   ```

3. **반드시 다시 켠다.**

   ```
   sudo -u deployer docker compose -f docker-compose.prod.yml start blackbox
   ```

4. 1분 안에 `🟢 해결` 메시지가 두 개 오면 모두 끝났다.

5분 넘게 꺼 두면 "Airflow 멈춤"도 함께 온다.

## 토큰을 바꿀 때

`.env`만 고치면 이미 떠 있는 컨테이너는 옛 토큰을 계속 쓴다. 알림이 조용히 끊기므로 컨테이너까지 다시 띄운다.

1. 2-1과 2-2를 다시 해서 새 토큰을 `TOKEN`에 넣는다.
2. 토큰 줄만 바꾼다.

   ```
   sudo -u deployer sed -i '/^TELEGRAM_BOT_TOKEN=/d' /srv/insa/.env
   printf '\nTELEGRAM_BOT_TOKEN=%s\n' "$TOKEN" | sudo -u deployer tee -a /srv/insa/.env > /dev/null
   ```

3. 토큰을 쓰는 컨테이너를 다시 띄운다. 돌던 예약 작업은 끊기므로 DB 백업 시각(0, 6, 12, 18시)은 피한다.

   ```
   cd /srv/insa
   sudo -u deployer docker compose -f docker-compose.prod.yml up -d --no-deps grafana airflow airflow-scheduler airflow-dag-processor airflow-triggerer
   ```

4. 4번을 다시 해서 알림이 오는지 확인한다.

## 안 될 때

| 증상 | 원인 | 할 일 |
|---|---|---|
| 배포가 `.env에 TELEGRAM_BOT_TOKEN을 채워야 합니다`로 실패 | 값이 비어 있다 | 2번을 하고 GitHub Actions에서 실패한 `deploy`를 다시 실행한다 |
| 2-4에서 `chat not found` | 대화방 번호가 틀렸거나 봇에게 말을 건 적이 없다 | 1번의 9를 하고 2-3부터 다시 한다 |
| 2-4에서 `bot was blocked by the user` | 봇을 차단했다 | 텔레그램에서 차단을 풀고 2-4를 다시 한다 |
| 시험 메시지는 왔는데 4번에서 안 온다 | 그라파나가 못 보냈다 | 아래 명령으로 오류를 본다 |
| UptimeRobot은 Down인데 사이트는 열린다 | 주소를 잘못 넣었다 | 3-1을 다시 하고 URL의 `https://`와 `/api/v1/health`를 확인한다 |

```
cd /srv/insa
sudo -u deployer docker compose -f docker-compose.prod.yml logs --since 10m grafana | grep -iE 'telegram|notify'
```

이 출력에는 토큰이 섞일 수 있으니 그대로 남에게 보내지 않는다.

알림이 오는 기준은 [DEPLOY.md](DEPLOY.md#텔레그램-알림)에 있다.
