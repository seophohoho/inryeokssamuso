import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, mock, test } from "node:test";
import { recordError, writeError } from "../src/shared/errorLog.js";

const USER_ID = "3f1c2a9e-5b7d-4c1a-9e2f-6a8b0c4d1e2f";
let folder: string;

beforeEach(() => {
  folder = mkdtempSync(join(tmpdir(), "error-log-"));
  process.env.ERROR_LOG_DIR = folder;
  mock.method(console, "error", () => {});
});

afterEach(() => {
  mock.restoreAll();
  delete process.env.ERROR_LOG_DIR;
  rmSync(folder, { recursive: true });
});

const lines = () => readdirSync(folder).flatMap((name) => readFileSync(join(folder, name), "utf8").trimEnd().split("\n").map((line) => JSON.parse(line)));

test("오류 한 건을 한 줄로 적는다", () => {
  recordError("채팅 저장 실패", new Error("INTERNAL_ERROR", { cause: new Error("원인") }), USER_ID);
  recordError("위치 저장 실패 (3명)", "문자열 오류");

  const [first, second] = lines();
  assert.deepEqual([first.service, first.user_id, first.message, first.cause], ["REALTIME", USER_ID, "채팅 저장 실패", "Error: INTERNAL_ERROR"]);
  assert.match(first.detail, /errorLog\.test\.ts/);
  assert.match(first.detail, /원인/);
  assert.deepEqual([second.user_id, second.cause], [null, "문자열 오류"]);
  assert.equal(readdirSync(folder)[0], `realtime-${first.occurred_at.slice(0, 10)}.jsonl`);
});

test("화면 로그에는 회원 번호를 남기지 않는다", () => {
  recordError("채팅 저장 실패", new Error("INTERNAL_ERROR"), USER_ID);

  const printed = (console.error as unknown as { mock: { calls: { arguments: unknown[] }[] } }).mock.calls;
  assert.equal(printed.length, 1);
  assert.ok(!printed[0].arguments.map(String).join(" ").includes(USER_ID));
});

test("폴더가 없어도 게임 서버를 멈추지 않는다", () => {
  process.env.ERROR_LOG_DIR = join(folder, "missing");
  assert.doesNotThrow(() => writeError("실패", new Error("원인")));

  delete process.env.ERROR_LOG_DIR;
  assert.doesNotThrow(() => writeError("실패", new Error("원인")));
  assert.deepEqual(readdirSync(folder), []);
});
