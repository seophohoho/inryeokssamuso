import assert from "node:assert/strict";
import { mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join as under } from "node:path";
import { after, test } from "node:test";
import { join, outside, realtimeConfig, shutdown, sleep, until, watchWeather } from "./support.js";

after(shutdown);

const seen = ({ room }: Awaited<ReturnType<typeof join>>) => room.state.weather && { kind: room.state.weather.kind, temperature: room.state.weather.temperature };

test("정한 지역의 날씨를 받아 모든 채널에 알린다", async () => {
  const people = [await join({ channel: 1 }), await join({ channel: 2 })];
  for (const one of people) {
    await until(() => seen(one));
    assert.deepEqual(seen(one), { kind: "snow", temperature: -2 });
  }
  const asked = new URL(outside.asked[0]!, "http://localhost").searchParams;
  assert.equal(asked.get("latitude"), String(realtimeConfig.weather.latitude));
  assert.equal(asked.get("longitude"), String(realtimeConfig.weather.longitude));
  assert.equal(outside.asked.length, 1);
});

test("받지 못하면 마지막 날씨를 그대로 두고, 다시 받으면 바꾼다", async () => {
  const folder = mkdtempSync(under(tmpdir(), "weather-"));
  process.env.ERROR_LOG_DIR = folder;
  const { refresh_ms, retry_ms } = realtimeConfig.weather;
  Object.assign(realtimeConfig.weather, { refresh_ms: 20, retry_ms: 20 });
  const stop = watchWeather();
  try {
    const one = await join();
    await until(() => seen(one));
    const broken = [{ status: 500 }, { status: 200, current: undefined }, { status: 200, current: { temperature_2m: 3, weather_code: 42 } }, { status: 200, current: { temperature_2m: "3", weather_code: 0 } }];
    for (const answer of broken) {
      Object.assign(outside, answer);
      const before = outside.asked.length;
      await until(() => outside.asked.length > before + 2);
      await sleep(100);
      assert.deepEqual(seen(one), { kind: "snow", temperature: -2 });
    }
    const lines = readdirSync(folder).flatMap((name) => readFileSync(under(folder, name), "utf8").trim().split("\n"));
    assert.equal(lines.length, 1);
    Object.assign(outside, { status: 200, current: { temperature_2m: -0.3, weather_code: 0 } });
    await until(() => seen(one)?.kind === "clear");
    assert.equal(seen(one)!.temperature, 0);
  } finally {
    stop();
    Object.assign(realtimeConfig.weather, { refresh_ms, retry_ms });
    delete process.env.ERROR_LOG_DIR;
    rmSync(folder, { recursive: true });
  }
  const asked = outside.asked.length;
  await sleep(200);
  assert.ok(outside.asked.length <= asked + 1);
});
