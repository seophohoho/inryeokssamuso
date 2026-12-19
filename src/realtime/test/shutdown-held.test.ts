import assert from "node:assert/strict";
import { after, test } from "node:test";
import { calls, cutNetwork, join, shutdown, slow, sleep, stopServer, until } from "./support.js";

after(shutdown);

test("잡아 둔 사람만 남은 채 서버를 내려도 공부를 끝낸다", async () => {
  const a = await join({ position: { map_key: "reading_room", x: 192, y: 728, direction: "NE" } });
  a.room.send("seat_take", { seat_id: "13" });
  await until(() => a.map("reading_room").seats.get("13"));
  cutNetwork(a);
  await sleep(200);
  slow.set("PATCH /study-sessions", 300);
  await stopServer();
  assert.ok(calls.some((call) => call.method === "PATCH" && call.answered), "공부 끝");
});
