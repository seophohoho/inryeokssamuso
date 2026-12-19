import assert from "node:assert/strict";
import { after, test } from "node:test";
import { calls, cutNetwork, join, shutdown, slow, sleep, stopServer, until } from "./support.js";

after(shutdown);

test("서버를 내릴 때 앉은 사람의 공부와 위치를 저장하고 끝난다", async () => {
  const a = await join({ position: { map_key: "reading_room", x: 192, y: 728, direction: "NE" } });
  const b = await join();
  a.room.send("seat_take", { seat_id: "13" });
  await until(() => a.map("reading_room").seats.get("13"));
  b.room.send("move_input", { seq: 1, up: false, down: false, left: false, right: true, run: false });
  await sleep(200);
  const c = await join({ position: { map_key: "reading_room", x: 192, y: 728, direction: "NE" } });
  c.room.send("seat_take", { seat_id: "14" });
  await until(() => c.map("reading_room").seats.get("14"));
  cutNetwork(c);
  await sleep(200);
  slow.set("PATCH /study-sessions", 300);
  slow.set("PUT /positions", 300);
  await stopServer();
  assert.equal(calls.filter((call) => call.method === "PATCH" && call.answered).length, 2, "공부 끝");
  assert.ok(calls.some((call) => call.method === "PUT" && call.answered), "위치 저장");
});
