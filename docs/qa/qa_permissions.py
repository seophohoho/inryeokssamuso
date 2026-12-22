import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

from qa_chat import BASE, Client

sys.stdout.reconfigure(encoding="utf-8")
here = Path(__file__).parent
owner = Client("qa_tester")
other = Client("qa_0001")
anonymous = Client(None)

conversation = owner.conversation("QA 권한")
results = json.loads((here / "result_recommend.json").read_text(encoding="utf-8"))
recommendation = next(t["payload"]["recommendation_id"] for r in results for t in r["tools"] if (t.get("payload") or {}).get("recommendation_id"))


def show(label, response, limit=220):
    status, body = response
    print(f"{label} -> {status} {body[:limit]}")


show("비로그인 대화 목록", anonymous.call("GET", "/agent/conversations"))
show("비로그인 교육생 목록", anonymous.call("GET", "/students"))
show("타인 대화 메시지 조회", other.call("GET", f"/agent/conversations/{conversation}/messages"))
show("타인 대화에 메시지 전송", other.call("POST", f"/agent/conversations/{conversation}/messages", {"content": "안녕"}))
show("타인 대화 삭제", other.call("DELETE", f"/agent/conversations/{conversation}"))
show("타인 추천 결과 조회", other.call("GET", f"/recommendations/{recommendation}"))
show("본인 추천 결과 조회", owner.call("GET", f"/recommendations/{recommendation}"), 80)

no_csrf = Client("qa_tester")
del no_csrf.headers["X-CSRFToken"]
show("CSRF 헤더 없는 대화 생성", no_csrf.call("POST", "/agent/conversations", {"title": "x"}))

status, body = owner.call("GET", "/students?keyword=qa_0114")
user_id = json.loads(body)["data"]["items"][0]["user_id"]
print("교육생 목록 필드 ->", sorted(json.loads(body)["data"]["items"][0]))
status, body = owner.call("GET", f"/students/{user_id}")
print("교육생 상세 필드 ->", status, sorted(json.loads(body)["data"]))
status, body = owner.call("GET", "/students?size=100")
print("교육생 목록 size=100 ->", status, len(json.loads(body)["data"]["items"]), json.loads(body)["meta"])

for path in ("/internal/v1/", "/admin/", "/_cat/indices", "/api/v1/agent/conversations"):
    try:
        with urllib.request.urlopen(BASE.removesuffix("/api/v1") + path, timeout=20) as response:
            print(path, "->", response.status, response.read(80))
    except urllib.error.HTTPError as error:
        print(path, "->", error.code, error.read(80))
