import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

DEFAULT_ENDPOINT = "https://models.github.ai/inference/chat/completions"
DEFAULT_MODELS = ("openai/gpt-4.1-mini", "openai/gpt-4o-mini")
MAX_LOG_CHARS = 10000
MAX_STAT_CHARS = 3000

SYSTEM_PROMPT = """너는 SSAFY 교육생 팀 매칭 및 메타버스 플랫폼 '인력싸무소'의 릴리스 패치노트 작성자다.
주어진 커밋 이력과 변경 파일 요약에만 근거해서 한국어 마크다운 패치노트를 작성한다.

규칙:
- 없는 기능이나 추측을 쓰지 않는다.
- 맨 위에 버전 제목(# v0.1.0 등)은 적지 않는다. 1~2문장의 간결한 핵심 요약으로 시작한다.
- 아래 섹션 중 해당 내용이 있는 섹션만 포함한다.
  ## ✨ 새 기능
  ## 🐛 버그 수정
  ## 🔧 개선 및 운영
  ## 📝 문서
- 각 항목은 '- '로 시작하는 간결한 한국어 문장으로 작성하고, 비슷한 변경은 하나로 묶는다.
- 함수명, 변수명, 내부 파일 경로보다 사용자나 운영자가 체감하는 변경 중심으로 적는다.
- AI, 모델 이름, 자동 생성 문구 같은 도구 흔적을 절대 넣지 않는다."""


def run_git(args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def collect_changes(prev_tag: str, target_sha: str) -> tuple[str, str]:
    rev_range = f"{prev_tag}..{target_sha}" if prev_tag else target_sha
    log_text = run_git(
        ["log", "--no-merges", "-n", "80", "--format=---%n%h %s%n%b", rev_range]
    )
    if not log_text:
        log_text = run_git(
            ["log", "-n", "30", "--format=---%n%h %s%n%b", rev_range]
        )
    stat_text = ""
    if prev_tag:
        stat_text = run_git(["diff", "--stat", rev_range])
    return log_text[:MAX_LOG_CHARS], stat_text[:MAX_STAT_CHARS]


def build_user_prompt(release_tag: str, prev_tag: str, log_text: str, stat_text: str) -> str:
    parts = [
        f"이번 배포 버전: {release_tag}",
        f"이전 배포 버전: {prev_tag or '없음 (최초 릴리스)'}",
        "",
        "[커밋 이력]",
        log_text,
    ]
    if stat_text:
        parts.extend(["", "[변경 파일 요약]", stat_text])
    return "\n".join(parts)


def request_completion(endpoint: str, token: str, model: str, user_prompt: str) -> str:
    payload = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 1200,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    choices = body.get("choices") or []
    if not choices:
        raise ValueError("응답에 choices가 없습니다")
    content = (choices[0].get("message") or {}).get("content") or ""
    content = content.strip()
    if not content:
        raise ValueError("생성된 패치노트 본문이 비어 있습니다")
    return content


def main() -> int:
    if len(sys.argv) != 2:
        print("사용법: release-notes.py <출력_파일_경로>", file=sys.stderr)
        return 1

    output_path = sys.argv[1]
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    release_tag = os.environ.get("RELEASE_TAG", "").strip()
    prev_tag = os.environ.get("PREV_TAG", "").strip()
    target_sha = os.environ.get("GITHUB_SHA", "HEAD").strip() or "HEAD"
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    endpoint = os.environ.get("RELEASE_NOTES_ENDPOINT", DEFAULT_ENDPOINT).strip()
    model_override = os.environ.get("RELEASE_NOTES_MODEL", "").strip()
    models = (model_override,) if model_override else DEFAULT_MODELS

    if not token or not release_tag:
        print("GH_TOKEN과 RELEASE_TAG가 필요합니다", file=sys.stderr)
        return 1

    try:
        log_text, stat_text = collect_changes(prev_tag, target_sha)
    except subprocess.CalledProcessError as exc:
        print(f"커밋 이력 수집 실패: {exc.stderr.strip()}", file=sys.stderr)
        return 1

    if not log_text:
        print("요약할 커밋 이력이 없습니다", file=sys.stderr)
        return 1

    user_prompt = build_user_prompt(release_tag, prev_tag, log_text, stat_text)
    notes = ""
    last_error = ""
    for model in models:
        try:
            notes = request_completion(endpoint, token, model, user_prompt)
            break
        except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError) as exc:
            last_error = f"{model}: {exc}"

    if not notes:
        print(f"패치노트 생성 실패 ({last_error})", file=sys.stderr)
        return 1

    if prev_tag and repo:
        compare_url = f"https://github.com/{repo}/compare/{prev_tag}...{release_tag}"
        if compare_url not in notes:
            notes = f"{notes}\n\n**전체 변경 내역**: {compare_url}"

    with open(output_path, "w", encoding="utf-8") as fp:
        fp.write(notes + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
