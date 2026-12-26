import assert from "node:assert/strict";
import { after, afterEach, test } from "node:test";
import { COMPASS, buildRoom, facingOf, stride, touches, type Room } from "../../shared/logic/room.js";
import { roomsFile } from "../src/config.js";
import { Leash, Outfit, PlayerState, behind, standBeside as beside, calls, failing, join, kept, leaveAll, onServer, realtimeConfig, shutdown, sleep, slow, until, type Player } from "./support.js";

afterEach(leaveAll);
after(shutdown);

const OPEN = { solids: [], grounded: () => true } as unknown as Room;
const PUPPY = { pet_key: "puppy", nickname: "콩이" };
const TICK = realtimeConfig.patch_rate_ms;
const REPORT = realtimeConfig.report_repeat_ms;

function outside(vehicle?: string) {
  const player = new PlayerState().assign({ x: 0, y: 0, direction: "SE", heading: "SE", moving: false, run: false, moved_at: 0, drink_key: "", drink_until: 0, outfit: new Outfit().assign(vehicle ? { vehicle, riding: true } : {}) });
  return { player, leash: new Leash(OPEN, player, PUPPY, 0) };
}

type Path = (ms: number) => { x: number; y: number };

function stroll({ player, leash }: ReturnType<typeof outside>, path: Path, { from = 0, walk = 2000, rest = 2000, late = 40, turns = [] as number[] } = {}) {
  const sent: { at: number; x: number; y: number; vx: number; vy: number }[] = [];
  const seen: { at: number; x: number; y: number }[] = [];
  const reports = [...Array.from({ length: Math.ceil(walk / REPORT) }, (_, i) => i * REPORT), ...turns].sort((a, b) => a - b).map((ms) => ({ ms, moving: true }));
  reports.push({ ms: walk, moving: false });
  let before = leash.pet.moved_at;
  for (let ms = 0; ms <= walk + rest; ms += TICK) {
    while (reports.length && reports[0]!.ms + late <= ms) {
      const { ms: time, moving } = reports.shift()!;
      const [here, next] = [path(time), path(time + 1)];
      const heading = moving ? facingOf(next.x - here.x, next.y - here.y) : player.heading;
      player.assign({ ...here, direction: heading, heading, moving, moved_at: from + time });
      leash.follow();
    }
    leash.follow();
    leash.walk(from + ms);
    const { x, y, vx, vy, moved_at } = leash.pet;
    if (moved_at !== before) sent.push({ at: ms, x, y, vx, vy });
    before = moved_at;
    seen.push({ at: ms, x: x + (vx * (from + ms - moved_at)) / 1000, y: y + (vy * (from + ms - moved_at)) / 1000 });
  }
  return { sent, seen };
}

const straight = (speed: number): Path => (ms) => ({ x: (speed * ms) / 1000, y: 0 });

test("속도에서 방향을 고르면 그 방향으로 걸을 때의 이름이 나온다", () => {
  for (const [key, [x, y]] of Object.entries(COMPASS)) assert.equal(facingOf(x + y, y - x), key);
});

test("펫은 주인이 멈추면 뒤에 떨어져 서고 더 보내지 않는다", () => {
  const walked = outside();
  const { sent } = stroll(walked, straight(96));
  const { pet } = walked.leash;
  assert.ok(Math.abs(walked.player.x - pet.x - 22) < 1, String(pet.x));
  assert.deepEqual([pet.vx, pet.vy], [0, 0]);
  assert.ok(sent.at(-1)!.at < 2500);
});

test("펫의 위치는 출발과 멈춤, 그 사이 250ms마다만 보낸다", () => {
  for (const [vehicle, speed] of [[undefined, 96], ["speedster", 288]] as const) {
    const { sent } = stroll(outside(vehicle), straight(speed));
    assert.ok(sent.length <= 2000 / REPORT + 4, `${vehicle} ${sent.length}`);
  }
});

test("탈것을 타도 같은 속도로 따라오고 화면이 이어 그린 자리가 튀지 않는다", () => {
  for (const [vehicle, speed] of [[undefined, 96], ...Object.entries(realtimeConfig.ride_speeds_px_per_s)] as [string | undefined, number][]) {
    const { player, leash } = outside(vehicle);
    const { sent, seen } = stroll({ player, leash }, straight(speed), { walk: 3000 });
    const middle = sent.filter(({ at }) => at > 1000 && at < 3000);
    for (const { vx } of middle) assert.ok(Math.abs(vx - speed) < 12, `${vehicle} ${vx}`);
    for (const { at, x } of seen.filter(({ at }) => at > 1000 && at < 3000)) {
      const apart = (speed * at) / 1000 - x;
      assert.ok(apart > 20 && apart < 60 + speed * 0.2, `${vehicle} ${at} ${apart}`);
    }
    assert.ok(player.x - leash.pet.x < 50, `${vehicle} ${leash.pet.x}`);
  }
});

test("펫은 주인이 꺾은 자리까지 와서 꺾는다", () => {
  const walked = outside();
  const { seen } = stroll(walked, (ms) => ({ x: Math.min(96, (96 * ms) / 1000), y: Math.max(0, (96 * (ms - 1000)) / 1000) }), { turns: [1000] });
  for (const { x, y } of seen) assert.ok(y < 15 || x > 76, `${x},${y}`);
  assert.ok(Math.abs(walked.player.y - walked.leash.pet.y - 22) < 1);
  for (const [i, { x, y }] of seen.entries()) assert.ok(!i || Math.hypot(x - seen[i - 1]!.x, y - seen[i - 1]!.y) < 14, `${i}`);
});

test("보고한 직후에 꺾어도 펫이 걷는 속도의 두 배보다 빨리 움직이지 않는다", () => {
  const ways = Object.values(COMPASS).map(([right, down]) => [(right + down) / Math.hypot(right + down, down - right), (down - right) / Math.hypot(right + down, down - right)] as const);
  for (const [n, a] of ways.entries()) {
    for (const [m, b] of ways.entries()) {
      for (const turn of [1001, 1010, 1100, 1249]) {
        const path: Path = (ms) => ({ x: 0.096 * (a[0] * Math.min(ms, turn) + b[0] * Math.max(0, ms - turn)), y: 0.096 * (a[1] * Math.min(ms, turn) + b[1] * Math.max(0, ms - turn)) });
        const { sent, seen } = stroll(outside(), path, { turns: [turn] });
        for (const { vx, vy } of sent) assert.ok(Math.hypot(vx, vy) < 96 * 2 + 1, `${n}>${m} ${turn} ${Math.hypot(vx, vy)}`);
        for (const [i, { x, y }] of seen.entries()) assert.ok(!i || Math.hypot(x - seen[i - 1]!.x, y - seen[i - 1]!.y) < 14, `${n}>${m} ${turn} ${i}`);
      }
    }
  }
});

test("펫은 어느 쪽으로 걸어도 주인 몸에 가리지 않게 옆으로 비켜 선다", () => {
  for (const [key, [right, down]] of Object.entries(COMPASS)) {
    const size = Math.hypot(right + down, down - right);
    const walked = outside();
    walked.player.assign({ direction: key, heading: key });
    stroll(walked, (ms) => ({ x: ((right + down) / size) * 0.096 * ms, y: ((down - right) / size) * 0.096 * ms }));
    const { player, leash } = walked;
    const [dx, dy] = [leash.pet.x - player.x, leash.pet.y - player.y];
    const screen = { x: dx - dy, y: (dx + dy) / 2 };
    assert.ok(Math.abs(screen.x) > 15 || screen.y > 0, `${key} ${screen.x},${screen.y}`);
    assert.ok(Math.abs(Math.hypot(dx, dy) - Math.hypot(22, 14)) < 1, key);
  }
});

test("탈것에서 내려 간격이 줄면 순간이동하지 않고 걸어서 붙는다", () => {
  const walked = outside("speedster");
  stroll(walked, straight(288), { walk: 1000 });
  const far = walked.leash.pet.x;
  walked.player.outfit = new Outfit();
  const steps: number[] = [];
  for (let now = 3050; now < 5000; now += TICK) {
    walked.leash.walk(now);
    if (walked.leash.pet.vx) steps.push(walked.leash.pet.vx);
  }
  assert.ok(steps.length && Math.max(...steps) <= 121, String(steps));
  assert.ok(walked.leash.pet.x > far + 20);
  assert.ok(Math.abs(walked.player.x - walked.leash.pet.x - 22) < 1);
});

test("제자리에서 보고를 되풀이해도 발자취가 쌓이지 않는다", () => {
  const { player, leash } = outside();
  for (let now = 1; now < 5000; now++) {
    player.assign({ moving: now % 2 === 0, moved_at: now });
    leash.follow();
    if (now % TICK === 0) leash.walk(now);
  }
  assert.ok(leash.marks < 10, String(leash.marks));
  assert.equal(Math.round(leash.pet.x), -22);
});

test("오래 걸어도 지난 발자취를 버린다", () => {
  const walked = outside();
  stroll(walked, straight(96), { walk: 60_000 });
  assert.ok(walked.leash.marks < 10, String(walked.leash.marks));
});

test("벽에 등을 대고 서면 펫은 벽을 넘지 않는 데까지만 물러난다", () => {
  for (const key of Object.keys(roomsFile.rooms)) {
    const room = buildRoom(roomsFile, key);
    for (let x = 8; x < room.cols * 32; x += 40) {
      for (let y = 8; y < room.rows * 32; y += 40) {
        const free = room.grounded(x, y) && !room.solids.some((box) => touches({ x, y, half: roomsFile.half }, box));
        if (!free) continue;
        for (const direction of Object.keys(COMPASS)) {
          for (const at of [behind(room, { x, y, direction }, 22), beside(room, { x, y }, direction, 22)]) {
            assert.ok(room.grounded(at.x, at.y), `${key} ${x},${y} ${direction}`);
            assert.ok(!room.solids.some((box) => touches({ ...at, half: 4 }, box, -0.5)), `${key} ${x},${y} ${direction}`);
          }
        }
      }
    }
  }
});

const petOf = (watcher: Player, of: Player, map?: string) => watcher.map(map)?.pets.get(of.userId);

test("가구 사이를 걸어도 펫이 지나는 자리는 바닥이고 가구 속이 아니다", () => {
  const ways = Object.entries(COMPASS);
  let [inside, all] = [0, 0];
  for (const key of Object.keys(roomsFile.rooms)) {
    const room = buildRoom(roomsFile, key);
    const spots = Array.from({ length: room.cols * room.rows }, (_, i) => ({ x: (i % room.cols) * 32 + 16, y: Math.floor(i / room.cols) * 32 + 16, half: roomsFile.half }));
    const starts = spots.filter((at) => room.grounded(at.x, at.y) && !room.solids.some((box) => touches(at, box))).filter((_, i) => i % 12 === 0);
    for (const [n, start] of starts.entries()) {
      const player = new PlayerState().assign({ x: start.x, y: start.y, direction: "S", heading: "S", moving: false, run: false, moved_at: 0, drink_key: "", drink_until: 0, outfit: new Outfit() });
      const leash = new Leash(room, player, PUPPY, 0);
      let at = start;
      for (let ms = 0; ms < 12_000; ms += TICK) {
        const [heading, [right, down]] = ways[(n + Math.floor(ms / 1500) * 3) % 8]!;
        if (ms % REPORT === 0) player.assign({ x: at.x, y: at.y, direction: heading, heading, moving: true, moved_at: ms });
        at = stride(room, at, right, down, 96, TICK);
        leash.follow();
        leash.walk(ms);
        const spot = { x: leash.pet.x, y: leash.pet.y, half: 1 };
        all++;
        if (!room.grounded(spot.x, spot.y) || room.solids.some((box) => touches(spot, box))) inside++;
      }
    }
  }
  assert.ok(inside / all < 0.005, `${inside}/${all}`);
});

test("입장권에 실린 펫이 주인 곁에 나타나고 주인이 나가면 사라진다", async () => {
  const watcher = await join();
  const a = await join({ pet: PUPPY });
  await until(() => petOf(watcher, a));
  assert.deepEqual([petOf(watcher, a).pet_key, petOf(watcher, a).nickname], ["puppy", "콩이"]);
  assert.equal(petOf(watcher, watcher), undefined);
  await a.room.leave();
  await until(() => !petOf(watcher, a));
});

test("펫을 바꾸고 이름을 짓고 집에 두면 다른 사람 화면이 따라 바뀐다", async () => {
  const watcher = await join();
  const a = await join();
  for (const [pet, name] of [[{ pet_key: "chick", nickname: null }, ""], [{ pet_key: "chick", nickname: "삐약" }, "삐약"], [PUPPY, "콩이"]] as const) {
    kept.pet = pet;
    a.room.send("character_changed", {});
    await until(() => petOf(watcher, a)?.pet_key === pet.pet_key && petOf(watcher, a).nickname === name);
  }
  kept.pet = null;
  a.room.send("character_changed", {});
  await until(() => !petOf(watcher, a));
});

test("주인이 걸으면 펫이 걸어서 따라온다", async () => {
  const watcher = await join();
  const a = await join({ pet: { pet_key: "puppy", nickname: null } });
  await until(() => petOf(watcher, a));
  const start = { x: petOf(watcher, a).x, y: petOf(watcher, a).y };
  const { x, y, epoch } = onServer(a);
  const begin = Date.now();
  for (let i = 0; i <= 4; i++) {
    a.room.send("move_report", { epoch, x: x + i * 16, y: y - i * 16, direction: "N", heading: "N", moving: i < 4, run: false, sent_at: begin + i * 240 });
    await sleep(240);
  }
  await until(() => petOf(watcher, a).vx === 0 && Math.hypot(petOf(watcher, a).x - start.x, petOf(watcher, a).y - start.y) > 40);
  assert.equal(petOf(watcher, a).direction, facingOf(16, -16));
  const { x: endX, y: endY } = onServer(a);
  assert.ok(Math.hypot(endX - petOf(watcher, a).x, endY - petOf(watcher, a).y) < 30);
});

test("맵을 옮기면 펫도 함께 옮겨 간다", async () => {
  const watcher = await join();
  const a = await join({ pet: PUPPY });
  await until(() => petOf(watcher, a));
  a.room.send("map_travel", { map_key: "cafe" });
  await until(() => petOf(a, a, "cafe"));
  await until(() => !petOf(watcher, a));
  assert.equal(petOf(a, a, "cafe").nickname, "콩이");
  const { x, y } = onServer(a);
  assert.ok(Math.hypot(petOf(a, a, "cafe").x - x, petOf(a, a, "cafe").y - y) < 30);
});

test("펫을 묻는 사이에 나간 사람의 펫은 남지 않는다", async () => {
  const watcher = await join();
  const a = await join();
  kept.pet = PUPPY;
  slow.set("GET /characters", 200);
  a.room.send("character_changed", {});
  await until(() => calls.some(({ path }) => path === `/characters/${a.userId}`));
  await a.room.leave();
  await sleep(350);
  assert.equal(petOf(watcher, a), undefined);
});

test("펫을 읽지 못하면 데리고 있던 펫이 그대로 남는다", async () => {
  const watcher = await join();
  const a = await join({ pet: PUPPY });
  await until(() => petOf(watcher, a));
  failing.add("GET /characters");
  a.room.send("character_changed", {});
  await until(() => calls.some(({ path, answered }) => path === `/characters/${a.userId}` && answered));
  await sleep(100);
  assert.equal(petOf(watcher, a)?.pet_key, "puppy");
});
