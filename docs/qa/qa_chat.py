import http.cookiejar
import json
import secrets
import string
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://localhost:8000/api/v1"
ROOT = Path(__file__).resolve().parents[2]


def token_for(login_id):
    command = ["docker", "compose", "exec", "-T", "api", "python", "manage.py", "issue_dev_token", login_id]
    output = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return output.strip().splitlines()[-1]


class Client:
    def __init__(self, login_id="qa_tester"):
        csrf = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32))
        self.headers = {"Content-Type": "application/json", "X-CSRFToken": csrf}
        cookies = f"csrftoken={csrf}"
        if login_id:
            cookies += f"; access_token={token_for(login_id)}"
        self.headers["Cookie"] = cookies

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(BASE + path, data=data, headers=self.headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()

    def conversation(self, title="QA"):
        status, body = self.call("POST", "/agent/conversations", {"title": title})
        return json.loads(body)["data"]["id"]

    def ask(self, conversation_id, content):
        started = time.time()
        status, body = self.call("POST", f"/agent/conversations/{conversation_id}/messages", {"content": content})
        result = {"question": content, "status": status, "tools": [], "answer": "", "seconds": 0}
        if status != 200:
            result["answer"] = body
        name = None
        for line in body.splitlines():
            if line.startswith("event: "):
                name = line[7:]
            elif line.startswith("data: ") and status == 200:
                data = json.loads(line[6:])
                if name == "tool_call":
                    result["tools"].append({"name": data["tool_name"], "arguments": data["arguments"]})
                elif name == "delta":
                    result["answer"] += data["text"]
                elif name == "error":
                    result["answer"] += "[error] " + data["message"]
        result["seconds"] = round(time.time() - started, 1)
        if result["tools"]:
            status, body = self.call("GET", f"/agent/conversations/{conversation_id}/messages?size=30")
            rows = [row for row in json.loads(body)["data"]["items"] if row["role"] == "TOOL"]
            for tool, row in zip(result["tools"], reversed(rows[: len(result["tools"])])):
                tool["payload"] = row["tool_payload"]
        return result


def brief(result):
    print(f"\nQ: {result['question']}  [{result['status']}, {result['seconds']}s, {len(result['answer'])}자]")
    for tool in result["tools"]:
        payload = tool.get("payload") or {}
        print(f"  tool {tool['name']} {json.dumps(tool['arguments'], ensure_ascii=False)}")
        for item in payload.get("items") or []:
            student = item["student"]
            names = ",".join(t["name"] for t in student["technologies"])
            print(f"    - {item['match_type']} {item['score']} {student['nickname']} {student['participation_status']} {student['desired_roles']} [{names}]")
        if "students" in payload:
            for student in payload["students"]:
                names = ",".join(t["name"] for t in student["technologies"])
                print(f"    - {student['nickname']} {student['participation_status']} {student['class_no']}반 {student['desired_roles']} [{names}]")
        for contest in payload.get("contests") or []:
            print(f"    - {contest['source_title']} 마감 {contest['apply_ends_on']}")
    print("A:", result["answer"])


def run(cases_file, out_file):
    cases = json.loads(Path(cases_file).read_text(encoding="utf-8"))
    client = Client()
    results = []
    for case in cases:
        conversation_id = client.conversation(f"QA {case['id']}")
        for index, question in enumerate(case["turns"], start=1):
            result = client.ask(conversation_id, question)
            result["id"] = f"{case['id']}" + (f"-{index}" if len(case["turns"]) > 1 else "")
            results.append(result)
            print(f"\n## {result['id']}", end="")
            brief(result)
        Path(out_file).write_text(json.dumps(results, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run(sys.argv[1], sys.argv[2])
