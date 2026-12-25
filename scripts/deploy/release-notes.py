import json
import os
import re
import subprocess
import sys

NOTES_TITLE = "# 패치노트"
SECTIONS = ("## ✨ 새 기능", "## 🐛 버그 수정", "## 🔧 개선 및 운영", "## 📝 문서")


def extract_notes(body: str) -> str:
    text = re.sub(r"<!--.*?-->", "", body.replace("\r\n", "\n"), flags=re.DOTALL)
    lines = [line.rstrip() for line in text.split("\n")]
    if NOTES_TITLE not in lines:
        raise ValueError(f"배포 PR 본문에 '{NOTES_TITLE}' 구역이 없습니다")
    notes = "\n".join(
        line for line in lines[lines.index(NOTES_TITLE) + 1 :] if not line.startswith("**전체 변경 내역**")
    )
    return re.sub(r"\n{3,}", "\n\n", notes).strip()


def check_notes(notes: str) -> None:
    if not notes:
        raise ValueError("패치노트 구역이 비어 있습니다")
    for line in notes.split("\n"):
        if line.lstrip().startswith("#") and line not in SECTIONS:
            raise ValueError(f"'{line}'은 쓸 수 없는 제목입니다. 쓸 수 있는 제목: {', '.join(SECTIONS)}")
    summary, *sections = re.split(r"^(?=## )", notes, flags=re.MULTILINE)
    if not summary.strip() or summary.startswith("- "):
        raise ValueError("패치노트는 한두 문장의 요약으로 시작해야 합니다")
    if not sections:
        raise ValueError(f"섹션이 하나도 없습니다. 쓸 수 있는 섹션: {', '.join(SECTIONS)}")
    for section in sections:
        title, *items = section.strip().split("\n")
        if not any(re.match(r"- \S", item) for item in items):
            raise ValueError(f"'{title}' 섹션에 '- '로 시작하는 항목이 없습니다")


def run(args: list[str]) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def fetch_released_pulls(repo: str, prev_tag: str, target_sha: str) -> list[dict]:
    rev_range = f"{prev_tag}..{target_sha}" if prev_tag else target_sha
    commits = set(run(["git", "rev-list", "--first-parent", rev_range]).split())
    pulls = json.loads(run(["gh", "api", f"repos/{repo}/pulls?state=closed&base=main&per_page=100"]))
    merged = [pull for pull in pulls if pull["merged_at"] and pull["merge_commit_sha"] in commits]
    return sorted(merged, key=lambda pull: pull["merged_at"])


def combine_notes(all_notes: list[str]) -> str:
    summaries = {}
    items = {title: {} for title in SECTIONS}
    for notes in all_notes:
        summary, *sections = re.split(r"^(?=## )", notes, flags=re.MULTILINE)
        summaries[summary.strip()] = None
        for section in sections:
            title, _, content = section.partition("\n")
            for item in re.split(r"^(?=- )", content, flags=re.MULTILINE):
                if item.strip():
                    items[title][item.strip()] = None
    parts = [" ".join(summaries)]
    parts += [f"{title}\n\n" + "\n".join(found) for title, found in items.items() if found]
    return "\n\n".join(parts)


def check_pull_request() -> int:
    try:
        notes = extract_notes(os.environ.get("PR_BODY", ""))
        check_notes(notes)
    except ValueError as exc:
        print(f"::error title=패치노트::{exc}")
        return 1
    print(notes)
    return 0


def write_release_notes(output_path: str) -> int:
    repo = os.environ["GITHUB_REPOSITORY"]
    release_tag = os.environ["RELEASE_TAG"]
    prev_tag = os.environ.get("PREV_TAG", "")
    try:
        pulls = fetch_released_pulls(repo, prev_tag, os.environ["GITHUB_SHA"])
    except subprocess.CalledProcessError as exc:
        print(f"::warning title=패치노트::배포 PR을 찾지 못했습니다: {exc.stderr.strip()}")
        return 1

    all_notes = []
    for pull in pulls:
        try:
            notes = extract_notes(pull["body"] or "")
            check_notes(notes)
            all_notes.append(notes)
        except ValueError as exc:
            print(f"::warning title=패치노트::#{pull['number']}의 패치노트를 뺐습니다: {exc}")
    if not all_notes:
        print("::warning title=패치노트::올릴 패치노트가 없어 GitHub 기본 형식을 씁니다")
        return 1

    notes = combine_notes(all_notes)
    if prev_tag:
        notes += f"\n\n**전체 변경 내역**: https://github.com/{repo}/compare/{prev_tag}...{release_tag}"
    with open(output_path, "w", encoding="utf-8") as fp:
        fp.write(notes + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(write_release_notes(sys.argv[1]) if len(sys.argv) > 1 else check_pull_request())
