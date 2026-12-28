import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { readFileSync } from "node:fs";
import type { AddressInfo } from "node:net";
import { after, afterEach, test } from "node:test";
import { setImmediate as breathe } from "node:timers/promises";
import { COMPASS, MAX_STEP_MS, bodyHalf, buildRoom, footSpeed, ridden, sinks, stride, touches, type Room, type RoomsFile, type Walker } from "../../shared/logic/room.js";
import { beside, calls, channelList, closeTab, comeBack, cutNetwork, drinksConfig, drunk, endSwap, failing, forgetPositions, join, judge, leaveAll, newOutfit, onServer, realtimeConfig, recallPosition, refusing, renamed, sdk, shutdown, sleep, slow, startMetrics, ticket, until, type Player } from "./support.js";

afterEach(leaveAll);
after(shutdown);

const rooms: RoomsFile = JSON.parse(readFileSync(new URL("../../shared/config/rooms.json", import.meta.url), "utf8"));
const LIBRARY = { map_key: "reading_room", x: 192, y: 728, direction: "NE" };

function walked(x: number, y: number, ms: number, speed = 96, half = rooms.half): Walker {
  const room = buildRoom(rooms, "guild_hall_example");
  let at = { x: 288, y: 480, half };
  for (let left = ms; left > 0; left -= 50) at = stride(room, at, x, y, speed, left);
  return at;
}

async function ride(player: Player, vehicle: string | null, swapping = false) {
  newOutfit.vehicle = vehicle;
  player.room.send("character_changed", {});
  await until(() => (onServer(player).outfit.vehicle ?? null) === vehicle && onServer(player).outfit.hat === "cap_01");
  if (!swapping) endSwap(player);
}

async function getOff(player: Player, swapping = false) {
  newOutfit.riding = false;
  player.room.send("character_changed", {});
  await until(() => onServer(player).outfit.riding === false);
  if (!swapping) endSwap(player);
}

function report(player: Player, body: { x?: number; y?: number; direction?: string; heading?: string; moving?: boolean; run?: boolean; sent_at?: number; epoch?: number }) {
  const { x, y, epoch } = onServer(player);
  player.room.send("move_report", { epoch, x, y, direction: "E", heading: "E", moving: false, run: false, sent_at: Date.now(), ...body });
}

const studyCalls = (method: string) => calls.filter((call) => call.method === method && call.path.startsWith("/study-sessions"));

test("채널 5개가 정원 50으로 열려 있다", async () => {
  const channels = await channelList();
  assert.deepEqual(channels.map((item) => [item.channel_no, item.user_count, item.capacity]), [1, 2, 3, 4, 5].map((no) => [no, 0, 50]));
});

test("채널별 접속자 수를 모니터링용 측정값으로 내보낸다", async () => {
  await join({ channel: 2 });
  const metrics = await startMetrics(0);
  try {
    const response = await fetch(`http://127.0.0.1:${(metrics.address() as AddressInfo).port}/metrics`);
    const lines = (await response.text()).split("\n");
    assert.match(response.headers.get("content-type")!, /^text\/plain; version=0\.0\.4/);
    assert.ok(lines.includes('game_channel_users{channel="1"} 0'));
    assert.ok(lines.includes('game_channel_users{channel="2"} 1'));
    assert.ok(lines.includes('game_channel_capacity{channel="5"} 50'));
  } finally {
    metrics.close();
  }
});

test("화면은 룸을 새로 만들 수 없다", async () => {
  await assert.rejects(sdk().create("world", { ticket: await ticket(randomUUID()) }));
  await assert.rejects(sdk().joinOrCreate("world", { ticket: await ticket(randomUUID()) }));
});

test("틀리거나 만료된 입장권은 4102로 거절한다", async () => {
  const { room_id } = (await channelList())[0]!;
  for (const bad of ["x", await ticket(randomUUID(), null, { secret: "wrong-secret-wrong-secret-wrong-secret" }), await ticket(randomUUID(), null, { expires: "-1s" })]) {
    await assert.rejects(sdk().joinById(room_id, { ticket: bad }), (error: any) => error.code === 4102);
  }
  assert.equal((await channelList())[0]!.user_count, 0);
});

test("로비 입구에 서고 같은 맵 사람만 보인다", async () => {
  const a = await join();
  const b = await join();
  await until(() => a.map().players.size === 2);
  assert.equal(a.room.state.maps.size, 1);
  assert.deepEqual([a.me().x, a.me().y, a.me().direction, a.me().outfit.top, a.me().skin_color], [288, 480, "N", "hoodie_01", "#dea57c"]);
  assert.equal(a.me().outfit.laptop, "basic");
  const c = await join({ position: LIBRARY });
  assert.deepEqual([...c.room.state.maps.keys()], ["reading_room"]);
  await sleep(150);
  assert.equal(a.map().players.size, 2);
  assert.equal(b.map().players.size, 2);
});

test("멀리 있어도 문이 있는 맵으로 옮긴다", async () => {
  const watcher = await join();
  const a = await join();
  a.room.send("map_travel", { map_key: "nowhere" });
  assert.equal((await a.got("travel_failed")).code, "INVALID_MAP");
  a.room.send("map_travel", { map_key: "cafe" });
  await until(() => a.map("cafe")?.players.get(a.userId) && !a.map());
  assert.deepEqual([a.me().x, a.me().y, a.me().direction], [440, 224, "NW"]);
  await until(() => watcher.map().players.size === 1);
  a.room.send("map_travel", { map_key: "guild_hall_example" });
  await until(() => a.map()?.players.get(a.userId) && !a.map("cafe"));
  assert.deepEqual([a.me().x, a.me().y, a.me().direction], [16, 448, "SE"]);
});

test("로비 정문으로 공원에 나갔다가 정문 앞으로 돌아온다", async () => {
  const a = await join();
  a.room.send("map_travel", { map_key: "park" });
  await until(() => a.map("park")?.players.get(a.userId) && !a.map());
  assert.deepEqual([a.me().x, a.me().y, a.me().direction], [1024, 177, "SW"]);
  a.room.send("map_travel", { map_key: "cafe" });
  assert.equal((await a.got("travel_failed")).code, "INVALID_MAP");
  a.room.send("map_travel", { map_key: "guild_hall_example" });
  await until(() => a.map()?.players.get(a.userId) && !a.map("park"));
  assert.deepEqual([a.me().x, a.me().y, a.me().direction], [288, 498, "NE"]);
});

const voteCalls = () => calls.filter((call) => call.path === "/popularity-votes");

test("같은 맵에 있는 사람의 인기도를 바꾸면 바뀐 값을 누른 사람에게만 보낸다", async () => {
  const a = await join();
  const b = await join();
  a.room.send("popularity_vote", { client_vote_id: "v1", target_id: b.userId, value: -1 });
  assert.deepEqual(await a.got("popularity_voted"), { client_vote_id: "v1", popularity: 4 });
  assert.deepEqual(voteCalls().map(({ method, body }) => [method, body]), [["POST", { voter_id: a.userId, target_id: b.userId, value: -1 }]]);
  await sleep(100);
  assert.deepEqual(b.inbox.filter(({ type }) => type.startsWith("popularity")), []);
});

test("자신이나 다른 맵, 다른 채널에 있는 사람의 인기도는 저장하러 가지 않고 거절한다", async () => {
  const a = await join();
  const reader = await join({ position: LIBRARY });
  const away = await join({ channel: 2 });
  for (const [target_id, code] of [[a.userId, "SELF_VOTE"], [reader.userId, "NOT_HERE"], [away.userId, "NOT_HERE"], [randomUUID(), "NOT_HERE"]]) {
    a.room.send("popularity_vote", { client_vote_id: "v1", target_id, value: 1 });
    assert.deepEqual(await a.got("popularity_failed"), { client_vote_id: "v1", code });
  }
  assert.equal(voteCalls().length, 0);
});

test("1과 -1이 아닌 인기도나 잘못된 메시지는 버린다", async () => {
  const a = await join();
  const b = await join();
  const good = { client_vote_id: "v1", target_id: b.userId, value: 1 };
  for (const wrong of [{ value: undefined }, { value: 2 }, { value: "1" }, { target_id: 3 }, { client_vote_id: undefined }, { client_vote_id: 1 }, { client_vote_id: "v".repeat(51) }]) a.room.send("popularity_vote", { ...good, ...wrong });
  for (const message of [null, {}]) a.room.send("popularity_vote", message);
  await sleep(150);
  assert.equal(voteCalls().length, 0);
  assert.deepEqual(a.inbox.filter(({ type }) => type.startsWith("popularity")), []);
});

test("앞의 인기도를 저장하는 동안 또 누르면 거절하고 끝나면 다시 받는다", async () => {
  slow.set("POST /popularity-votes", 200);
  const a = await join();
  const b = await join();
  a.room.send("popularity_vote", { client_vote_id: "v1", target_id: b.userId, value: 1 });
  a.room.send("popularity_vote", { client_vote_id: "v2", target_id: b.userId, value: -1 });
  assert.deepEqual(await a.got("popularity_failed"), { client_vote_id: "v2", code: "TOO_FAST" });
  assert.equal((await a.got("popularity_voted")).client_vote_id, "v1");
  assert.equal(voteCalls().length, 1);
  a.room.send("popularity_vote", { client_vote_id: "v3", target_id: b.userId, value: 1 });
  await a.got("popularity_voted");
  assert.equal(voteCalls().length, 2);
});

test("30분이 지나지 않았으면 남은 시간을, 저장에 실패하면 실패를 알린다", async () => {
  const a = await join();
  const b = await join();
  const message = "12분 뒤에 다시 할 수 있습니다.";
  refusing.set("POST /popularity-votes", { code: "VOTE_COOLDOWN", message });
  a.room.send("popularity_vote", { client_vote_id: "v3", target_id: b.userId, value: 1 });
  assert.deepEqual(await a.got("popularity_failed"), { client_vote_id: "v3", code: "VOTE_COOLDOWN", message });
  refusing.clear();
  failing.add("POST /popularity-votes");
  a.room.send("popularity_vote", { client_vote_id: "v3", target_id: b.userId, value: 1 });
  assert.deepEqual(await a.got("popularity_failed"), { client_vote_id: "v3", code: "VOTE_FAILED" });
});

test("보고한 자리로 옮기고 남에게는 걷는 방향과 시각이 함께 보인다", async () => {
  const watcher = await join();
  const a = await join();
  const seen = () => watcher.map().players.get(a.userId);
  await until(seen);
  const start = Date.now();
  const { x, y } = walked(1, 0, 200);
  report(a, { moving: true, run: true, sent_at: start });
  report(a, { x, y, direction: "NE", moving: true, sent_at: start + 200 });
  await until(() => seen().x === x);
  assert.deepEqual([seen().y, seen().direction, seen().heading, seen().moving, seen().run, seen().moved_at, seen().epoch], [y, "NE", "E", true, false, start + 200, 0]);
});

test("보고가 1.5초 끊기면 멈춘 것으로 본다", async () => {
  const a = await join();
  report(a, { moving: true });
  await until(() => a.me().moving);
  const since = Date.now();
  await until(() => !a.me().moving, 4000);
  assert.ok(Date.now() - since > realtimeConfig.report_timeout_ms - 300, String(Date.now() - since));
  assert.deepEqual([a.me().x, a.me().y, a.me().epoch], [288, 480, 0]);
});

test("너무 빨리 왔다는 보고는 버리고 되돌리며 옛 번호의 보고는 받지 않는다", async () => {
  const a = await join();
  const start = Date.now();
  const far = walked(1, 0, 1000);
  const near = walked(1, 0, 100);
  report(a, { moving: true, sent_at: start });
  report(a, { x: far.x, y: far.y, moving: true, sent_at: start + 200 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y, a.me().moving], [288, 480, false]);
  report(a, { x: near.x, y: near.y, epoch: 0 });
  await sleep(150);
  assert.deepEqual([a.me().x, a.me().epoch], [288, 1]);
  report(a, { x: near.x, y: near.y });
  await until(() => a.me().x === near.x);
  assert.equal(a.me().epoch, 1);
});

test("멈춰 있던 시간은 걸은 거리로 쳐주지 않는다", async () => {
  const a = await join();
  await sleep(600);
  const { x, y } = walked(1, 0, 500);
  report(a, { x, y });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [288, 480]);
});

test("뛴다고 알린 만큼만 더 멀리 받는다", async () => {
  const a = await join();
  const start = Date.now() - 1000;
  const { x, y } = walked(1, 0, 1000);
  report(a, { moving: true, run: true, sent_at: start });
  report(a, { x, y, moving: true, run: true, sent_at: start + 410 });
  await until(() => a.me().x === x);
  report(a, { x: 288, y: 480, sent_at: start + 500 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [x, y]);
});

test("탈것을 타면 탈것 속도까지 받고 뛴다고 알려도 더 받지 않는다", async () => {
  const a = await join();
  await ride(a, "kart");
  const fast = realtimeConfig.ride_speeds_px_per_s.kart;
  const start = Date.now() - 1000;
  const { x, y } = walked(1, 0, 500, fast);
  const far = walked(1, 0, 700, fast);
  report(a, { moving: true, run: true, sent_at: start });
  report(a, { x, y, moving: true, run: true, sent_at: start + 400 });
  await until(() => a.me().x === x);
  assert.equal(a.me().epoch, 0);
  report(a, { x: far.x, y: far.y, moving: true, run: true, sent_at: start + 450 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [x, y]);
});

const FAST = drinksConfig.drinks.find(({ speed_multiplier }) => speed_multiplier > 1)!;
const CALM = drinksConfig.drinks.find(({ speed_multiplier }) => speed_multiplier === 1)!;
const sipped = ({ drink_key }: { drink_key: string }, ms: number) => ({ drink_key, until: new Date(Date.now() + ms).toISOString() });
const sipOf = ({ drink_key, drink_until }: { drink_key: string; drink_until: number }) => [drink_key, drink_until];

const OPEN = { solids: [], solidsNear: () => [], grounded: () => true } as unknown as Room;

function reaches(speed: number, { run = false, vehicle = null as string | null, drink = FAST, ms = 0 } = {}) {
  const now = Date.now();
  const body = { epoch: 0, x: speed, y: 0, direction: "E", heading: "E", moving: true, run, sent_at: now } as const;
  const sip = { drink_key: drink.drink_key, drink_until: now + ms };
  return judge(OPEN, { x: 0, y: 0 }, { at: now - 1000, moving: true, run, spare: -16 }, body, now, vehicle, rooms.half, sip) !== null;
}

test("속도 음료를 마시면 걷기와 뛰기가 그만큼 빨라진다", () => {
  const boost = FAST.speed_multiplier;
  for (const [run, speed] of [[false, realtimeConfig.move_speed_px_per_s], [true, realtimeConfig.run_speed_px_per_s]] as const) {
    assert.ok(reaches(speed * boost, { run, ms: 60_000 }));
    assert.ok(!reaches(speed * boost + 1, { run, ms: 60_000 }));
    assert.ok(reaches(speed, { run, ms: -2000 }));
    assert.ok(!reaches(speed + 1, { run, ms: -2000 }));
    assert.ok(!reaches(speed + 1, { run, ms: 60_000, drink: CALM }));
  }
});

test("음료가 없거나 끝났거나 모르는 음료면 원래 속도다", () => {
  const boosts = { fast: 1.2 };
  assert.equal(footSpeed(100, { drink_key: "fast", drink_until: 5000 }, 4999, boosts), 120);
  assert.equal(footSpeed(100, { drink_key: "fast", drink_until: 5000 }, 5000, boosts), 100);
  assert.equal(footSpeed(100, { drink_key: "gone", drink_until: 5000 }, 1, boosts), 100);
  assert.equal(footSpeed(100, undefined, 1, boosts), 100);
});

test("음료 효과는 탈것에 붙지 않는다", () => {
  for (const [vehicle, speed] of Object.entries(realtimeConfig.ride_speeds_px_per_s)) {
    assert.ok(reaches(speed, { vehicle, ms: 60_000 }), vehicle);
    assert.ok(!reaches(speed + 1, { vehicle, ms: 60_000 }), vehicle);
  }
});

test("음료를 샀다고 알리면 Django에 물어 룸 상태에 싣고 바꿔 마시면 따라 바뀐다", async () => {
  const watcher = await join();
  const a = await join();
  for (const drink of [FAST, CALM]) {
    const active = sipped(drink, 60_000);
    drunk.active_drink = active;
    a.room.send("character_changed", {});
    await until(() => watcher.map().players.get(a.userId)?.drink_key === drink.drink_key);
    assert.deepEqual(sipOf(watcher.map().players.get(a.userId)), [drink.drink_key, Date.parse(active.until)]);
  }
  drunk.active_drink = { drink_key: null, until: null };
  a.room.send("character_changed", {});
  await until(() => a.me().drink_key === "" && a.me().drink_until === 0);
});

test("닉네임을 바꿨다고 알리면 다른 사람 화면과 새 채팅의 이름이 바뀌고 맵을 옮겨도 남는다", async () => {
  const watcher = await join();
  const a = await join();
  renamed.nickname = "바꾼 이름";
  a.room.send("character_changed", {});
  await until(() => watcher.map().players.get(a.userId)?.nickname === "바꾼 이름");
  a.room.send("chat_send", { client_message_id: "1", content: "안녕" });
  assert.deepEqual((await watcher.got("chat_message")).sender, { user_id: a.userId, nickname: "바꾼 이름" });
  a.room.send("map_travel", { map_key: "cafe" });
  await until(() => a.map("cafe")?.players.get(a.userId));
  assert.equal(a.me().nickname, "바꾼 이름");
});

test("입장권에 실린 음료가 들어올 때부터 있고 맵을 옮겨도 남는다", async () => {
  const active_drink = sipped(FAST, 60_000);
  const expected = [FAST.drink_key, Date.parse(active_drink.until)];
  const a = await join({ active_drink });
  assert.deepEqual(sipOf(a.me()), expected);
  a.room.send("map_travel", { map_key: "cafe" });
  await until(() => a.map("cafe")?.players.get(a.userId));
  assert.deepEqual(sipOf(a.me()), expected);
  assert.deepEqual(sipOf((await join()).me()), ["", 0]);
});

test("가장 빠른 음료를 마시고 뛰어도 한 걸음에 얇은 벽을 넘지 못한다", () => {
  const boost = Math.max(...drinksConfig.drinks.map(({ speed_multiplier }) => speed_multiplier));
  const step = (realtimeConfig.run_speed_px_per_s * boost * MAX_STEP_MS) / 1000;
  assert.ok(step <= rooms.half * 2, String(step));
});

test("가까운 벽만 골라도 닿는 벽을 빠뜨리지 않는다", async () => {
  for (const key of Object.keys(rooms.rooms)) {
    await breathe();
    const room = buildRoom(rooms, key);
    for (let x = -20; x < room.cols * 32 + 20; x += 17) {
      for (let y = -20; y < room.rows * 32 + 20; y += 17) {
        for (const half of [1, 12, 64, 90]) {
          const at = { x, y, half };
          const touched = (boxes: readonly (typeof room.solids)[number][]) => boxes.filter((box) => touches(at, box));
          assert.deepEqual(touched(room.solidsNear(x, y, half)), touched(room.solids), `${key} ${x},${y} ${half}`);
        }
      }
    }
  }
});

test("빠른 탈것이 모서리를 스쳐도 화면이 간 길을 서버가 받는다", async () => {
  const { ride_half_px: ride, ride_slim_vehicles: slim, ride_mid_half_px: mid, ride_mid_vehicles: mids, ride_speeds_px_per_s: speeds } = realtimeConfig;
  const refused: string[] = [];
  let tried = 0;
  for (const vehicle of ["speedster", "superbike", "pegasus"]) {
    const half = bodyHalf(vehicle, { foot: rooms.half, ride, slim, mid, mids });
    for (const key of Object.keys(rooms.rooms)) {
      await breathe();
      const room = buildRoom(rooms, key);
      for (let x = 8; x < room.cols * 32; x += 23) {
        for (let y = 8; y < room.rows * 32; y += 23) {
          const from = { x, y, half };
          if (!room.grounded(x, y) || room.solids.some((box) => touches(from, box))) continue;
          for (const [heading, way] of Object.entries(COMPASS)) {
            let to: Walker = from;
            for (let i = 0; i < 5; i++) to = stride(room, to, ...way, speeds[vehicle], MAX_STEP_MS);
            const now = 1_000_000;
            const report = { epoch: 0, x: to.x, y: to.y, direction: heading, heading, moving: true, run: false, sent_at: now } as Parameters<typeof judge>[3];
            tried++;
            if (!judge(room, from, { at: now - 5 * MAX_STEP_MS, moving: true, run: false, spare: 32 }, report, now, vehicle, half)) refused.push(`${vehicle} ${key} ${x},${y} ${heading}`);
          }
        }
      }
    }
  }
  assert.ok(tried > 1000);
  assert.deepEqual(refused, []);
});

test("벽과 살짝 겹친 채 출발해도 벽 너머로 튀지 않고 서버가 받는다", async () => {
  const { ride_half_px: ride, move_speed_px_per_s: walk, ride_speeds_px_per_s: speeds } = realtimeConfig;
  const wrong: string[] = [];
  let tried = 0;
  for (const [vehicle, half, speed] of [[null, rooms.half, walk], ["kart", ride, speeds.kart], ["speedster", ride, speeds.speedster]] as const) {
    for (const key of Object.keys(rooms.rooms)) {
      await breathe();
      const room = buildRoom(rooms, key);
      for (const [x0, y0, x1, y1] of room.solids) {
        for (const lap of [0.05, 0.45]) {
          const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
          for (const [x, y] of [[x1 + half - lap, cy], [x0 - half + lap, cy], [cx, y1 + half - lap], [cx, y0 - half + lap]]) {
            if (!room.grounded(x, y)) continue;
            for (const [heading, way] of Object.entries(COMPASS)) {
              for (const ms of [1000 / 144, 1000 / 60]) {
                const to = stride(room, { x, y, half }, ...way, speed, ms);
                const now = 1_000_000;
                const report = { epoch: 0, x: to.x, y: to.y, direction: heading, heading, moving: true, run: false, sent_at: now } as Parameters<typeof judge>[3];
                const taken = judge(room, { x, y }, { at: now - ms, moving: true, run: false, spare: 32 }, report, now, vehicle, half);
                tried++;
                if (!taken || Math.hypot(to.x - x, to.y - y) > (speed * ms) / 1000 + 1) wrong.push(`${vehicle} ${key} ${x},${y} ${heading}`);
              }
            }
          }
        }
      }
    }
  }
  assert.ok(tried > 1000);
  assert.equal(wrong.length, 0, wrong.slice(0, 5).join(" / "));
});

test("벽에 붙어 조금씩 파고드는 보고를 되풀이해도 벽 속으로 들어가지 못한다", () => {
  const room = buildRoom(rooms, "guild_hall_example");
  const half = rooms.half;
  let tried = 0;
  for (const [x0, y0, x1, y1] of room.solids) {
    const y = (y0 + y1) / 2;
    const edge = x1 + half - 0.5;
    if (x1 - x0 < 2 * half || !room.grounded(edge, y) || room.solids.some((box) => touches({ x: edge, y, half }, box, -0.5))) continue;
    let [at, pace] = [{ x: edge, y }, { at: 0, moving: true, run: false, spare: 32 }];
    for (let now = 50; now <= 60_000; now += 50) {
      const report = { epoch: 0, x: at.x - 0.009, y, direction: "W", heading: "W", moving: true, run: false, sent_at: now } as Parameters<typeof judge>[3];
      const taken = judge(room, at, pace, report, now);
      if (taken) [at, pace] = [{ x: report.x, y }, taken];
    }
    tried++;
    assert.ok(edge - at.x < 0.01, `${x0},${y0} ${edge - at.x}`);
  }
  assert.ok(tried > 5, `${tried}`);
});

test("벽 옆에서 탈것을 타서 겹치면 더 들어가지 못하고 나올 수는 있다", async () => {
  const { ride_half_px: ride, ride_mid_half_px: mid, ride_speeds_px_per_s: speeds } = realtimeConfig;
  const now = 1_000_000;
  const wrong: string[] = [];
  let [tried, held] = [0, 0];
  for (const [vehicle, half] of [["unicorn", mid], ["speedster", ride]] as const) {
    for (const key of Object.keys(rooms.rooms)) {
      await breathe();
      const room = buildRoom(rooms, key);
      for (const [x0, y0, x1, y1] of room.solids) {
        const [cx, cy] = [(x0 + x1) / 2, (y0 + y1) / 2];
        for (const [x, y] of [[x1 + rooms.half, cy], [x0 - rooms.half, cy], [cx, y1 + rooms.half], [cx, y0 - rooms.half]]) {
          const from = { x, y, half };
          if (!room.grounded(x, y) || room.solids.some((each) => touches({ x, y, half: rooms.half }, each))) continue;
          let isFree = false;
          for (const [heading, way] of Object.entries(COMPASS)) {
            const to = stride(room, from, ...way, speeds[vehicle], MAX_STEP_MS);
            const pace = { at: now - MAX_STEP_MS, moving: true, run: false, spare: 32 };
            const report = { epoch: 0, x: to.x, y: to.y, direction: heading, heading, moving: true, run: false, sent_at: now } as Parameters<typeof judge>[3];
            const deep = { ...report, x: x + Math.sign(cx - x) * 3, y: y + Math.sign(cy - y) * 3 };
            tried++;
            isFree ||= Math.hypot(to.x - x, to.y - y) > 0.01;
            if (sinks(from, to, room.solidsNear(x, y, 32)) || !judge(room, from, pace, report, now, vehicle, half)) wrong.push(`${vehicle} ${key} ${x},${y} ${heading}`);
            if (judge(room, from, pace, deep, now, vehicle, half)) wrong.push(`${vehicle} ${key} ${x},${y} 안쪽`);
          }
          if (!isFree) held++;
        }
      }
    }
  }
  assert.ok(tried > 1000);
  assert.equal(wrong.length, 0, `${wrong.length} ${wrong.slice(0, 5).join(" / ")}`);
  assert.equal(held, 0);
});

test("탈것 색이 룸 상태에 실리고 원래 색으로 돌리면 빠진다", async () => {
  const a = await join();
  newOutfit.vehicle_color = "#ffd67a";
  await ride(a, "kart");
  assert.equal(onServer(a).outfit.vehicle_color, "#ffd67a");
  newOutfit.vehicle_color = null;
  a.room.send("character_changed", {});
  await until(() => onServer(a).outfit.vehicle_color === undefined);
});

test("탈것은 모두 뛰는 사람보다 빠르다", () => {
  const slow = Object.entries(realtimeConfig.ride_speeds_px_per_s).filter(([, speed]) => speed <= realtimeConfig.run_speed_px_per_s);
  assert.deepEqual(slow, []);
});

test("느린 탈것은 빠른 탈것의 속도로 가지 못한다", async () => {
  const speeds = Object.entries(realtimeConfig.ride_speeds_px_per_s).sort((a, b) => a[1] - b[1]);
  const [slow, pace] = speeds[0];
  const far = walked(0, -1, 800, speeds[speeds.length - 1][1]);
  assert.ok(Math.hypot(far.x - 288, far.y - 480) > pace * 0.8 + 32);
  const a = await join();
  await ride(a, slow);
  const start = Date.now() - 1000;
  report(a, { direction: "N", heading: "N", moving: true, sent_at: start });
  report(a, { x: far.x, y: far.y, direction: "N", heading: "N", moving: true, sent_at: start + 800 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [288, 480]);
});

test("탈것에서 내리면 걷는 속도로 돌아간다", async () => {
  const a = await join();
  await ride(a, "kart");
  await ride(a, null);
  const start = Date.now() - 1000;
  const { x, y } = walked(1, 0, 500, realtimeConfig.ride_speeds_px_per_s.kart);
  report(a, { moving: true, sent_at: start });
  report(a, { x, y, moving: true, sent_at: start + 400 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [288, 480]);
});

test("내려도 룸 상태에 탈것이 남고 걷는 속도와 크기로 돌아간다", async () => {
  const watcher = await join();
  const a = await join();
  await ride(a, "kart");
  await getOff(a);
  await until(() => watcher.map().players.get(a.userId)?.outfit.riding === false);
  assert.equal(watcher.map().players.get(a.userId)?.outfit.vehicle, "kart");
  const thin = walked(-1, 0, 5000);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: thin.x, y: thin.y, direction: "W", heading: "W", moving: true, sent_at: start + 400 });
  await until(() => a.me().x === thin.x);
  const { x, y } = walked(1, 0, 600, realtimeConfig.ride_speeds_px_per_s.kart);
  report(a, { x, y, moving: true, sent_at: start + 800 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [thin.x, thin.y]);
});

test("타는 중 값이 없으면 고른 탈것에 탄 것으로 본다", () => {
  assert.equal(ridden({ vehicle: "kart" }), "kart");
  assert.equal(ridden({ vehicle: "kart", riding: true }), "kart");
  assert.equal(ridden({ vehicle: "kart", riding: false }), null);
  assert.equal(ridden({ vehicle: null, riding: true }), null);
  assert.equal(ridden({}), null);
});

test("달리는 중에 내리면 0.3초 동안만 탈것 속도를 봐준다", async () => {
  const pace = realtimeConfig.ride_speeds_px_per_s.speedster;
  const a = await join();
  await ride(a, "speedster");
  const start = Date.now() - 500;
  report(a, { moving: true, sent_at: start });
  await sleep(50);
  await getOff(a, true);
  for (const ms of [250, 500]) {
    const { x, y } = walked(1, 0, ms, pace);
    report(a, { x, y, moving: true, sent_at: start + ms });
    await until(() => a.me().x === x || a.me().epoch > 0);
    assert.equal(a.me().epoch, 0);
  }
  await sleep(350);
  const { x, y } = onServer(a);
  const later = Date.now();
  report(a, { direction: "W", heading: "W", moving: true, sent_at: later });
  await sleep(250);
  const back = walked(1, 0, 200, pace);
  assert.ok(Math.hypot(back.x - x, back.y - y) > 96 * 0.25 + 40);
  report(a, { x: back.x, y: back.y, direction: "W", heading: "W", moving: true, sent_at: later + 250 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [x, y]);
});

test("벽으로 걷는 중에 타면 0.3초 동안 걷는 크기를 봐준다", async () => {
  const a = await join();
  const thin = walked(-1, 0, 5000);
  const near = walked(-1, 0, 5000, 96, realtimeConfig.ride_half_px);
  assert.ok(near.x - thin.x > 2);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: near.x + 1, y: near.y - 1, direction: "W", heading: "W", moving: true, sent_at: start + 400 });
  await until(() => a.me().x === near.x + 1);
  await ride(a, "kart", true);
  for (const [x, y, ms] of [[near.x, near.y, 650], [thin.x, thin.y, 900]] as const) {
    report(a, { x, y, direction: "W", heading: "W", moving: true, sent_at: start + ms });
    await until(() => a.me().x === x || a.me().epoch > 0);
    assert.equal(a.me().epoch, 0);
  }
});

test("탈것을 타면 탈것 크기로 벽에 닿는 데까지만 받는다", async () => {
  const a = await join();
  await ride(a, "kart");
  const wall = walked(-1, 0, 5000, 96, realtimeConfig.ride_half_px);
  const thin = walked(-1, 0, 5000);
  assert.ok(wall.x > thin.x);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: wall.x, y: wall.y, direction: "W", heading: "W", sent_at: start + 300 });
  await until(() => a.me().x === wall.x);
  assert.equal(a.me().epoch, 0);
  report(a, { x: thin.x, y: thin.y, direction: "W", heading: "W", sent_at: start + 400 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [wall.x, wall.y]);
});

test("좁은 탈것을 타면 걷는 사람 크기로 벽에 닿는 데까지 받는다", async () => {
  const a = await join();
  await ride(a, realtimeConfig.ride_slim_vehicles[0]);
  const thin = walked(-1, 0, 5000);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: thin.x, y: thin.y, direction: "W", heading: "W", sent_at: start + 300 });
  await until(() => a.me().x === thin.x);
  assert.equal(a.me().epoch, 0);
  report(a, { x: thin.x - 6, y: thin.y + 6, direction: "W", heading: "W", sent_at: start + 400 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [thin.x, thin.y]);
});

test("가운데 크기 탈것을 타면 그 크기로 벽에 닿는 데까지만 받는다", async () => {
  const a = await join();
  await ride(a, realtimeConfig.ride_mid_vehicles[0]);
  const wall = walked(-1, 0, 5000, 96, realtimeConfig.ride_mid_half_px);
  const thin = walked(-1, 0, 5000);
  const wide = walked(-1, 0, 5000, 96, realtimeConfig.ride_half_px);
  assert.ok(wall.x > thin.x && wall.x < wide.x);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: wall.x, y: wall.y, direction: "W", heading: "W", sent_at: start + 300 });
  await until(() => a.me().x === wall.x);
  assert.equal(a.me().epoch, 0);
  report(a, { x: thin.x, y: thin.y, direction: "W", heading: "W", sent_at: start + 400 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y], [wall.x, wall.y]);
});

test("벽에 닿는 데까지는 받고 벽 너머는 되돌린다", async () => {
  const a = await join();
  const wall = walked(-1, 0, 5000);
  const start = Date.now() - 1000;
  report(a, { direction: "W", heading: "W", moving: true, sent_at: start });
  report(a, { x: wall.x, y: wall.y, direction: "W", heading: "W", sent_at: start + 500 });
  await until(() => a.me().x === wall.x);
  assert.deepEqual([a.me().y, a.me().direction, a.me().epoch], [wall.y, "W", 0]);
  report(a, { x: wall.x - 6, y: wall.y + 6, direction: "W", heading: "W", sent_at: start + 600 });
  await until(() => a.me().epoch === 1);
  assert.deepEqual([a.me().x, a.me().y, a.me().moving], [wall.x, wall.y, false]);
});

test("형식이 틀린 보고는 버리고 되돌리지도 않는다", async () => {
  const a = await join();
  a.room.send("move_report", { epoch: 0, x: "yes" });
  a.room.send("move_report", { epoch: 0, x: 290, y: 478, direction: "E", heading: "UP", moving: true, run: false, sent_at: Date.now() });
  a.room.send("move_report", { epoch: 0, x: 290, y: 478, direction: "E", heading: "E", moving: true, run: false, sent_at: "now" });
  await sleep(150);
  assert.deepEqual([a.me().x, a.me().y, a.me().moving, a.me().epoch], [288, 480, false, 0]);
});

test("앉으면 시작 시각이 남에게 보이고 일어나면 결과를 받는다", async () => {
  const watcher = await join({ position: LIBRARY });
  const a = await join({ position: beside("13") });
  const b = await join({ position: beside("13") });
  const at = beside("13");
  watcher.room.send("seat_take", { seat_id: "13" });
  assert.deepEqual(await watcher.got("seat_failed"), { seat_id: "13", code: "TOO_FAR" });
  a.room.send("seat_take", { seat_id: "13" });
  await until(() => watcher.map("reading_room").seats.get("13"));
  const seat = watcher.map("reading_room").seats.get("13");
  assert.equal(seat.user_id, a.userId);
  assert.ok(!Number.isNaN(Date.parse(seat.started_at)));
  assert.equal(studyCalls("POST")[0]!.body.user_id, a.userId);
  assert.equal(studyCalls("POST")[0]!.key, "test-internal-key");
  b.room.send("seat_take", { seat_id: "13" });
  assert.deepEqual(await b.got("seat_failed"), { seat_id: "13", code: "SEAT_TAKEN" });
  b.room.send("seat_take", { seat_id: "999" });
  assert.equal((await b.got("seat_failed")).code, "INVALID_SEAT");
  report(a, { x: at.x + 1, moving: true });
  await sleep(200);
  assert.deepEqual([a.me().x, a.me().y, a.me().moving, a.me().epoch], [at.x, at.y, false, 0]);
  a.room.send("seat_leave", {});
  assert.equal((await a.got("study_ended")).points, 11);
  await until(() => !watcher.map("reading_room").seats.get("13"));
  assert.deepEqual(studyCalls("PATCH")[0]!.body, { status: "ENDED" });
});

test("같은 좌석에 동시에 앉으면 한 명만 앉는다", async () => {
  slow.set("POST /study-sessions", 200);
  const a = await join({ position: beside("14") });
  const b = await join({ position: beside("14") });
  a.room.send("seat_take", { seat_id: "14" });
  b.room.send("seat_take", { seat_id: "14" });
  await until(() => a.map("reading_room").seats.get("14"));
  await sleep(300);
  assert.equal(studyCalls("POST").length, 1);
  assert.equal(a.inbox.concat(b.inbox).filter((entry) => entry.type === "seat_failed").length, 1);
});

test("소파 하나에 두 명이 나란히 앉는다", async () => {
  const hall = "guild_hall_example";
  const sofa = buildRoom(rooms, hall).layers.flatMap(({ things }) => things).find(({ seats }) => seats.length === 2)!;
  const [left, right] = sofa.seats.map(({ id }) => id);
  const a = await join({ position: beside(left, hall) });
  const b = await join({ position: beside(right, hall) });
  const c = await join({ position: beside(left, hall) });
  a.room.send("seat_take", { seat_id: left });
  await until(() => c.map(hall).seats.get(left));
  b.room.send("seat_take", { seat_id: right });
  await until(() => c.map(hall).seats.get(right));
  assert.equal(c.map(hall).seats.get(left).user_id, a.userId);
  assert.equal(c.map(hall).seats.get(right).user_id, b.userId);
  assert.equal(studyCalls("POST").length, 2);
  c.room.send("seat_take", { seat_id: left });
  assert.deepEqual(await c.got("seat_failed"), { seat_id: left, code: "SEAT_TAKEN" });
});

test("벤치에 앉으면 공부하지 않고 쉰다", async () => {
  const bench = buildRoom(rooms, "park").layers.flatMap(({ things }) => things).find(({ seats }) => seats.length === 2)!;
  const [left, right] = bench.seats.map(({ id }) => id);
  const a = await join({ position: beside(left, "park") });
  const b = await join({ position: beside(right, "park") });
  a.room.send("seat_take", { seat_id: left });
  await until(() => b.map("park").seats.get(left));
  assert.equal(b.map("park").seats.get(left).user_id, a.userId);
  assert.equal(b.map("park").seats.get(left).started_at, undefined);
  b.room.send("seat_take", { seat_id: left });
  assert.deepEqual(await b.got("seat_failed"), { seat_id: left, code: "SEAT_TAKEN" });
  b.room.send("seat_take", { seat_id: right });
  await until(() => a.map("park").seats.get(right));
  a.room.send("seat_leave", {});
  await until(() => !b.map("park").seats.get(left));
  await b.room.leave();
  await until(() => !a.map("park").seats.get(right));
  assert.equal(studyCalls("POST").length + studyCalls("PATCH").length, 0);
});

test("시작 저장을 기다리다 일어나도 공부를 끝낸다", async () => {
  slow.set("POST /study-sessions", 300);
  const a = await join({ position: beside("15") });
  a.room.send("seat_take", { seat_id: "15" });
  await sleep(50);
  a.room.send("seat_leave", {});
  await a.got("study_ended");
  assert.equal(studyCalls("PATCH").length, 1);
  assert.equal(a.map("reading_room").seats.get("15"), undefined);
});

test("일어나자마자 앉으면 끝 저장을 기다렸다가 시작을 보낸다", async () => {
  const a = await join({ position: beside("16") });
  a.room.send("seat_take", { seat_id: "16" });
  await until(() => a.map("reading_room").seats.get("16"));
  slow.set("PATCH /study-sessions", 300);
  a.room.send("seat_leave", {});
  a.room.send("seat_take", { seat_id: "16" });
  await until(() => studyCalls("PATCH").length === 1);
  await sleep(150);
  assert.equal(studyCalls("POST").length, 1);
  await a.got("study_ended");
  await until(() => studyCalls("POST").length === 2);
  assert.ok(studyCalls("PATCH")[0]!.answered);
  await until(() => a.map("reading_room").seats.get("16")?.user_id === a.userId);
});

test("앞 공부의 끝 저장을 기다리다 일어나면 시작을 보내지 않는다", async () => {
  const a = await join({ position: beside("16") });
  a.room.send("seat_take", { seat_id: "16" });
  await until(() => a.map("reading_room").seats.get("16"));
  slow.set("PATCH /study-sessions", 200);
  a.room.send("seat_leave", {});
  a.room.send("seat_take", { seat_id: "16" });
  a.room.send("seat_leave", {});
  await a.got("study_ended");
  await sleep(150);
  assert.equal(studyCalls("POST").length, 1);
  assert.equal(studyCalls("PATCH").length, 1);
  assert.equal(a.map("reading_room").seats.get("16"), undefined);
});

test("시작 저장에 실패하면 좌석을 풀고 알린다", async () => {
  failing.add("POST /study-sessions");
  const a = await join({ position: beside("21") });
  a.room.send("seat_take", { seat_id: "21" });
  assert.deepEqual(await a.got("seat_failed"), { seat_id: "21", code: "STUDY_FAILED" });
  assert.equal(a.map("reading_room").seats.get("21"), undefined);
  failing.clear();
  a.room.send("seat_take", { seat_id: "21" });
  await until(() => a.map("reading_room").seats.get("21"));
});

test("끝 저장에 실패하면 다시 보내지 않고 알린다", async () => {
  const a = await join({ position: beside("22") });
  a.room.send("seat_take", { seat_id: "22" });
  await until(() => a.map("reading_room").seats.get("22"));
  failing.add("PATCH /study-sessions");
  a.room.send("seat_leave", {});
  const { id } = await a.got("study_end_failed");
  assert.ok(id);
  await sleep(200);
  assert.equal(studyCalls("PATCH").length, 1);
});

test("앉은 채 맵을 옮기거나 나가면 공부가 끝난다", async () => {
  const watcher = await join({ position: LIBRARY });
  const a = await join({ position: beside("23") });
  a.room.send("seat_take", { seat_id: "23" });
  await until(() => watcher.map("reading_room").seats.get("23"));
  await a.room.leave();
  await until(() => studyCalls("PATCH").length === 1 && !watcher.map("reading_room").seats.get("23"));
  const b = await join({ position: beside("25") });
  b.room.send("seat_take", { seat_id: "25" });
  await until(() => watcher.map("reading_room").seats.get("25"));
  b.room.send("map_travel", { map_key: "guild_hall_example" });
  await b.got("study_ended");
  await until(() => b.map() && !watcher.map("reading_room").seats.get("25"));
});

async function seated(seat: string) {
  const watcher = await join({ position: LIBRARY });
  const a = await join({ position: beside(seat) });
  a.room.send("seat_take", { seat_id: seat });
  await until(() => watcher.map("reading_room").seats.get(seat));
  const library = () => watcher.map("reading_room");
  return { watcher, a, library, token: a.room.reconnectionToken };
}

test("네트워크가 끊기면 자리를 잡아 두고 돌아오면 그대로 이어진다", async () => {
  const { a, library, token } = await seated("28");
  cutNetwork(a);
  await sleep(300);
  assert.ok(library().seats.get("28"));
  assert.equal(library().players.size, 2);
  assert.equal((await channelList())[0]!.user_count, 2);
  assert.equal(studyCalls("PATCH").length, 0);
  const back = await comeBack(token, a.userId);
  await until(() => back.me());
  assert.equal((await channelList())[0]!.user_count, 2);
  back.room.send("seat_leave");
  await until(() => !library().seats.get("28") && back.inbox.some((entry) => entry.type === "study_ended"));
  assert.equal(studyCalls("PATCH").length, 1);
});

test("브라우저가 오프라인을 알려도 자리를 잡아 둔다", async () => {
  const { a, library } = await seated("28");
  a.room.connection.close(4010);
  await sleep(300);
  assert.ok(library().seats.get("28"));
  assert.equal(studyCalls("PATCH").length, 0);
});

test("기다려도 안 돌아오면 내보내고 공부를 끝낸다", async () => {
  const window = realtimeConfig.reconnect_window_ms;
  realtimeConfig.reconnect_window_ms = 500;
  try {
    const { a, library, token } = await seated("28");
    cutNetwork(a);
    await sleep(200);
    assert.ok(library().seats.get("28"));
    await until(() => !library().seats.get("28") && library().players.size === 1 && studyCalls("PATCH").length === 1);
    await assert.rejects(comeBack(token, a.userId));
    for (let i = 0; i < 100 && (await channelList())[0]!.user_count !== 1; i++) await sleep(20);
    assert.equal((await channelList())[0]!.user_count, 1);
  } finally {
    realtimeConfig.reconnect_window_ms = window;
  }
});

test("탭을 닫으면 기다리지 않고 내보낸다", async () => {
  const { a, library } = await seated("28");
  closeTab(a);
  await until(() => !library().seats.get("28") && library().players.size === 1 && studyCalls("PATCH").length === 1, 1000);
});

test("자리를 잡아 둔 사람이 새로 들어오면 잡아 둔 자리를 버린다", async () => {
  const { a, library, token } = await seated("28");
  cutNetwork(a);
  await sleep(200);
  const again = await join({ userId: a.userId, position: LIBRARY });
  await until(() => !library().seats.get("28") && studyCalls("PATCH").length === 1);
  assert.equal(library().players.size, 2);
  assert.ok(again.me());
  for (let i = 0; i < 100 && (await channelList())[0]!.user_count !== 2; i++) await sleep(20);
  assert.equal((await channelList())[0]!.user_count, 2);
  await assert.rejects(comeBack(token, a.userId));
});

for (const channel of [1, 2]) {
  test(`자리를 잡아 둔 사람이 ${channel}채널로 새로 들어와 앉으면 앞 공부를 끝낸 뒤 시작하고 결과를 새 연결에 보낸다`, async () => {
    const { a } = await seated("28");
    cutNetwork(a);
    await sleep(200);
    slow.set("PATCH /study-sessions", 300);
    const again = await join({ userId: a.userId, channel, position: beside("28") });
    again.room.send("seat_take", { seat_id: "28" });
    await until(() => studyCalls("PATCH").length === 1);
    await sleep(150);
    assert.equal(studyCalls("POST").length, 1);
    assert.equal((await again.got("study_ended")).points, 11);
    await until(() => again.map("reading_room").seats.get("28")?.user_id === a.userId);
    assert.equal(studyCalls("POST").length, 2);
    assert.equal(studyCalls("PATCH").length, 1);
  });
}

test("탈것을 탄 채 닿던 의자에는 탈것을 벗고 다시 들어와도 앉는다", async () => {
  const edge = beside("28", "reading_room", realtimeConfig.ride_half_px, 0);
  const chair = buildRoom(rooms, "reading_room").layers.flatMap(({ things }) => things).find(({ seats }) => seats.some(({ id }) => id === "28"))!;
  assert.ok(!touches({ x: edge.x, y: edge.y, half: rooms.half }, chair.boxes[0]!, chair.piece.near ?? 0));
  const a = await join({ position: edge });
  a.room.send("seat_take", { seat_id: "28" });
  await until(() => a.map("reading_room").seats.get("28")?.user_id === a.userId);
});

test("앞 공부의 끝을 저장하지 못해도 새 공부는 시작하고 새 연결에 알린다", async () => {
  const { a } = await seated("28");
  cutNetwork(a);
  await sleep(200);
  failing.add("PATCH /study-sessions");
  const again = await join({ userId: a.userId, position: beside("28") });
  again.room.send("seat_take", { seat_id: "28" });
  assert.ok((await again.got("study_end_failed")).id);
  await until(() => again.map("reading_room").seats.get("28")?.user_id === a.userId);
});

test("채팅은 맵이 달라도 같은 채널에만 보인다", async () => {
  const a = await join();
  const b = await join({ position: LIBRARY });
  const c = await join({ channel: 2 });
  a.room.send("chat_send", { client_message_id: "m1", content: "  안녕  " });
  const received = await b.got("chat_message");
  assert.deepEqual([received.content, received.channel_no, received.sender.user_id], ["안녕", 1, a.userId]);
  await a.got("chat_message");
  await sleep(100);
  assert.equal(c.inbox.length, 0);
  const saved = calls.find((call) => call.path === "/chat-messages")!.body;
  assert.deepEqual(Object.keys(saved).sort(), ["channel_no", "content", "sender_id", "sent_at"]);
});

test("빠른 채팅·빈 채팅·저장 실패는 보낸 사람에게 알린다", async () => {
  const a = await join();
  const b = await join();
  a.room.send("chat_send", { client_message_id: "m1", content: "하나" });
  a.room.send("chat_send", { client_message_id: "m2", content: "둘" });
  assert.deepEqual(await a.got("chat_failed"), { client_message_id: "m2", code: "TOO_FAST" });
  a.room.send("chat_send", { client_message_id: "m3", content: "   " });
  assert.equal((await a.got("chat_failed")).code, "INVALID_CONTENT");
  a.room.send("chat_send", { client_message_id: "m4", content: "가".repeat(501) });
  assert.equal((await a.got("chat_failed")).code, "INVALID_CONTENT");
  await b.got("chat_message");
  await sleep(1000);
  failing.add("POST /chat-messages");
  a.room.send("chat_send", { client_message_id: "m5", content: "셋" });
  assert.deepEqual(await a.got("chat_failed"), { client_message_id: "m5", code: "SAVE_FAILED" });
  await sleep(100);
  assert.equal(b.inbox.length, 0);
});

test("채팅은 보낸 순서대로 한 줄로 저장한다", async () => {
  slow.set("POST /chat-messages", 200);
  const a = await join();
  const b = await join();
  a.room.send("chat_send", { client_message_id: "m1", content: "먼저" });
  await sleep(20);
  b.room.send("chat_send", { client_message_id: "m2", content: "나중" });
  await sleep(100);
  assert.equal(calls.filter((call) => call.path === "/chat-messages").length, 1);
  assert.equal((await a.got("chat_message")).content, "먼저");
  assert.equal((await a.got("chat_message")).content, "나중");
});

test("같은 사람이 또 들어오면 먼저 연결을 4101로 끊는다", async () => {
  const watcher = await join({ position: LIBRARY });
  const userId = randomUUID();
  const first = await join({ userId, position: beside("27") });
  first.room.send("seat_take", { seat_id: "27" });
  await until(() => watcher.map("reading_room").seats.get("27"));
  const second = await join({ userId, position: LIBRARY });
  await until(() => first.left.length);
  assert.deepEqual(first.left, [4101]);
  await until(() => !watcher.map("reading_room").seats.get("27"));
  await sleep(150);
  assert.ok(watcher.map("reading_room").players.get(userId));
  assert.ok(second.me());
  assert.equal(watcher.map("reading_room").players.size, 2);
  const third = await join({ userId, channel: 3 });
  await until(() => second.left.length && watcher.map("reading_room").players.size === 1);
  assert.ok(third.me());
});

test("끊겼다 돌아온 옛 탭은 그 사이 들어온 다른 탭을 밀어내지 못한다", async () => {
  const userId = randomUUID();
  const old = await join({ userId, tab_id: "a" });
  cutNetwork(old);
  await sleep(200);
  const fresh = await join({ userId, tab_id: "b", channel: 2 });
  for (const channel of [1, 2]) await assert.rejects(join({ userId, tab_id: "a", channel, resume: true }), (error: any) => error.code === 4101);
  await sleep(100);
  assert.deepEqual(fresh.left, []);
  assert.ok(fresh.me());
  const chosen = await join({ userId, tab_id: "a" });
  await until(() => fresh.left.length);
  assert.deepEqual(fresh.left, [4101]);
  assert.ok(chosen.me());
});

test("다른 탭이 없으면 끊겼던 탭이 저절로 돌아온다", async () => {
  const userId = randomUUID();
  const old = await join({ userId, tab_id: "a" });
  const still = await join({ userId, tab_id: "a", resume: true });
  assert.ok(still.me());
  await until(() => old.left.length);
  await still.room.leave();
  await until(async () => (await channelList())[0]!.user_count === 0);
  assert.ok((await join({ userId, tab_id: "a", resume: true })).me());
});

test("10초가 안 돼도 나갈 때 위치를 저장하고 다시 들어오면 그 자리다", async () => {
  const userId = randomUUID();
  const a = await join({ userId });
  const to = walked(1, 0, 200);
  report(a, { x: to.x, y: to.y });
  await until(() => a.me().x === to.x);
  const at = [a.me().x, a.me().y];
  const same = (x: number, y: number) => assert.ok(Math.abs(x - at[0]) < 0.001 && Math.abs(y - at[1]) < 0.001, `${x},${y} != ${at}`);
  await a.room.leave();
  const saved = () => calls.filter((call) => call.path === "/positions").flatMap((call) => call.body.positions).filter((position) => position.user_id === userId).at(-1);
  await until(() => saved() && Math.abs(saved().x - at[0]!) < 0.001);
  const record = saved();
  assert.deepEqual([record.user_id, record.map_key, record.direction], [userId, "guild_hall_example", "E"]);
  same(record.x, record.y);
  const again = await join({ userId, channel: 4, position: LIBRARY });
  same(again.me().x, again.me().y);
});

test("저장을 마친 옛 위치 기록은 지우고 저장하지 못한 기록은 남긴다", async () => {
  const later = Date.now() + 10 * 60 * 1000;
  const saved = await join();
  report(saved, { x: 289, y: 479 });
  await until(() => saved.me().x === 289);
  await saved.room.leave();
  await until(() => calls.some((call) => call.path === "/positions" && call.answered));
  await sleep(50);
  forgetPositions(Date.now());
  assert.ok(recallPosition(saved.userId));
  failing.add("PUT /positions");
  const unsaved = await join();
  report(unsaved, { x: 289, y: 479 });
  await until(() => unsaved.me().x === 289);
  await unsaved.room.leave();
  await until(() => calls.filter((call) => call.path === "/positions" && call.answered).length === 2);
  await sleep(50);
  forgetPositions(later);
  assert.equal(recallPosition(saved.userId), undefined);
  assert.ok(recallPosition(unsaved.userId));
});

test("옷을 갈아입으면 Django에 물어 바꾸고 몰린 알림은 합친다", async () => {
  slow.set("GET /characters", 200);
  const watcher = await join();
  const a = await join();
  await until(() => watcher.map().players.get(a.userId));
  for (let i = 0; i < 5; i++) a.room.send("character_changed", {});
  await until(() => watcher.map().players.get(a.userId).outfit.hat === "cap_01");
  assert.equal(watcher.map().players.get(a.userId).skin_color, "#3a2b1c");
  assert.equal(watcher.map().players.get(a.userId).avatar_key, "cat_02");
  assert.equal(watcher.map().players.get(a.userId).outfit.laptop, "baekbook");
  await sleep(500);
  assert.equal(calls.filter((call) => call.path === `/characters/${a.userId}`).length, 2);
});

test("서버 시각을 돌려준다", async () => {
  const a = await join();
  a.room.send("time_sync_request", { client_sent: 123 });
  const reply = await a.got("time_sync_result");
  assert.equal(reply.client_sent, 123);
  assert.ok(Math.abs(reply.server_now - Date.now()) < 1000);
});

test("51번째 사람은 그 채널에 들어갈 수 없다", async () => {
  const crowd = await Promise.all(Array.from({ length: 50 }, () => join({ channel: 5 })));
  assert.equal((await channelList())[4]!.user_count, 50);
  await assert.rejects(join({ channel: 5 }));
  assert.ok(await join({ channel: 1 }));
  assert.equal(crowd.length, 50);
});
