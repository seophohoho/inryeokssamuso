import os
import re
import sys

NOTES_TITLE = "# 패치노트"
SECTIONS = ("## ✨ 새 기능", "## 🐛 버그 수정", "## 🔧 개선 및 운영", "## 📝 문서")


def extract_notes(body: str) -> str:
    text = re.sub(r"<!--.*?-->", "", body.replace("\r\n", "\n"), flags=re.DOTALL)
    lines = [line.rstrip() for line in text.split("\n")]
    if NOTES_TITLE not in lines:
        raise ValueError(f"배포 PR 본문에 '{NOTES_TITLE}' 구역이 없습니다")
    notes = []
    for line in lines[lines.index(NOTES_TITLE) + 1 :]:
        if line.startswith("# "):
            break
        notes.append(line)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(notes)).strip()


def check_notes(notes: str) -> None:
    if not notes:
        raise ValueError("패치노트 구역이 비어 있습니다")
    summary, *sections = re.split(r"^(?=## )", notes, flags=re.MULTILINE)
    if not summary.strip() or summary.lstrip().startswith(("- ", "#")):
        raise ValueError("패치노트는 한두 문장의 요약으로 시작해야 합니다")
    if not sections:
        raise ValueError(f"섹션이 하나도 없습니다. 쓸 수 있는 섹션: {', '.join(SECTIONS)}")
    for section in sections:
        title, *items = section.strip().split("\n")
        if title not in SECTIONS:
            raise ValueError(f"'{title}'은 쓸 수 없는 섹션입니다. 쓸 수 있는 섹션: {', '.join(SECTIONS)}")
        if not any(re.match(r"- \S", item) for item in items):
            raise ValueError(f"'{title}' 섹션에 '- '로 시작하는 항목이 없습니다")


def main() -> int:
    if len(sys.argv) > 2:
        print("사용법: PR_BODY=<배포 PR 본문> release-notes.py [출력_파일_경로]", file=sys.stderr)
        return 1

    try:
        notes = extract_notes(os.environ.get("PR_BODY", ""))
        check_notes(notes)
    except ValueError as exc:
        print(f"::error title=패치노트::{exc}")
        return 1

    if len(sys.argv) == 1:
        print(notes)
        return 0

    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    prev_tag = os.environ.get("PREV_TAG", "").strip()
    release_tag = os.environ.get("RELEASE_TAG", "").strip()
    if repo and prev_tag and release_tag and "**전체 변경 내역**" not in notes:
        notes += f"\n\n**전체 변경 내역**: https://github.com/{repo}/compare/{prev_tag}...{release_tag}"
    with open(sys.argv[1], "w", encoding="utf-8") as fp:
        fp.write(notes + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
