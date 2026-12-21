import * as Phaser from "phaser";
import type { GithubContributionDay } from "@shared/types/contracts";
import { clip, text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { SHADE, SIZE, SOFT, ceil3 } from "../ui/theme";

const CELL = 12;
const GAP = 3;
const PITCH = CELL + GAP;
const MOST_WEEKS = 53;
const LEAST_WEEKS = 13;
const SIDE = 30;
const TOP = 21;
const HEAD = 30;
const FOOT = 15;
const BOTTOM = 18;
const LINE = 3;
const SPARE = 6;
const DAY = 86400000;
const SHADES = [0xdbcdb8, 0x9be9a8, 0x40c463, 0x30a14e, 0x216e39];
const WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"];
const LABELED = [1, 3, 5];

const toTime = (date: string) => Date.parse(`${date}T00:00:00Z`);
const toDate = (time: number) => new Date(time).toISOString().slice(0, 10);
const seoulToday = () => toTime(new Date().toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" }));

function levels(counts: number[]) {
  const sorted = counts.filter((count) => count > 0).sort((a, b) => a - b);
  const at = (part: number) => sorted[Math.floor((sorted.length - 1) * part)] ?? 0;
  const edges = [at(0.25), at(0.5), at(0.75)];
  return (count: number) => (count <= 0 ? 0 : 1 + edges.filter((edge) => count > edge).length);
}

function spoken(time: number, count: number) {
  const when = new Date(time);
  const words = `${when.getUTCFullYear()}년 ${when.getUTCMonth() + 1}월 ${when.getUTCDate()}일 (${WEEKDAYS[when.getUTCDay()]})`;
  return `${words} · ${count ? `기여 ${count}회` : "기여 없음"}`;
}

export function grass(scene: Phaser.Scene, width: number, days: GithubContributionDay[]) {
  const weeks = Phaser.Math.Clamp(Math.floor((width - SIDE - SPARE * 8 + GAP) / PITCH), LEAST_WEEKS, MOST_WEEKS);
  const inner = SIDE + weeks * PITCH - GAP;
  const left = Math.max(0, Math.round((width - inner) / 2 / 3) * 3);
  const gridX = left + SIDE;
  const gridY = TOP + HEAD;
  const gridH = 7 * PITCH - GAP;
  const footY = gridY + gridH + FOOT;

  const today = seoulToday();
  const start = today - 364 * DAY;
  const first = today - (new Date(today).getUTCDay() + (weeks - 1) * 7) * DAY;
  const counted = new Map(days.map(({ date, count }) => [date, count]));
  const level = levels(days.map(({ count }) => count));
  const countOn = (time: number) => counted.get(toDate(time)) ?? 0;
  const timeAt = (col: number, row: number) => first + (col * 7 + row) * DAY;
  const shown = (time: number) => time >= start && time <= today;

  const box = new Phaser.GameObjects.Container(scene);
  const cells = new Phaser.GameObjects.Graphics(scene);
  for (let col = 0; col < weeks; col++) {
    for (let row = 0; row < 7; row++) {
      const time = timeAt(col, row);
      if (!shown(time)) continue;
      cells.fillStyle(SHADES[level(countOn(time))]).fillRect(gridX + col * PITCH, gridY + row * PITCH, CELL, CELL);
    }
  }

  const labels: Phaser.GameObjects.Text[] = [];
  const months: { col: number; month: number }[] = [];
  for (let col = 0; col < weeks; col++) {
    const time = Math.max(timeAt(col, 0), start);
    const month = new Date(time).getUTCMonth();
    if (!months.length || months[months.length - 1].month !== month) months.push({ col, month });
  }
  if (months.length > 1 && months[1].col - months[0].col < 3) months.shift();
  let free = 0;
  for (const { col, month } of months) {
    const x = gridX + col * PITCH;
    if (x < free) continue;
    const label = text(scene, `${month + 1}월`, { size: SIZE.small, color: SOFT }).setPosition(x, TOP);
    labels.push(label);
    free = x + label.width + SPARE;
  }
  for (const row of LABELED) {
    const label = text(scene, WEEKDAYS[row], { size: SIZE.small, color: SOFT });
    labels.push(label.setPosition(left, gridY + row * PITCH + Math.round((CELL - label.height) / 2)));
  }

  const legend = new Phaser.GameObjects.Container(scene);
  const less = text(scene, "적음", { size: SIZE.small, color: SOFT });
  const more = text(scene, "많음", { size: SIZE.small, color: SOFT });
  const chips = new Phaser.GameObjects.Graphics(scene);
  const chipsX = less.width + SPARE;
  const middle = Math.round((less.height - CELL) / 2);
  SHADES.forEach((shade, i) => chips.fillStyle(shade).fillRect(chipsX + i * PITCH, middle, CELL, CELL));
  more.setPosition(chipsX + SHADES.length * PITCH - GAP + SPARE, 0);
  legend.add([less, chips, more]);
  const legendWidth = more.x + more.width;
  legend.setPosition(left + inner - legendWidth, footY);

  const active = days.filter(({ count }) => count > 0);
  const best = Math.max(0, ...active.map(({ count }) => count));
  const calm = active.length ? `1년 중 ${active.length}일 기여 · 하루 최대 ${best}회` : "최근 1년 동안 기여가 없습니다.";
  const readout = text(scene, calm, { size: SIZE.small, bold: true }).setPosition(left, footY);
  const room = inner - legendWidth - SPARE * 3;
  clip(readout, room);

  const mark = new Phaser.GameObjects.Graphics(scene).setVisible(false);
  const height = ceil3(footY + Math.max(readout.height, less.height) + BOTTOM);
  const skin = new Skin(scene, "field", width, height);
  const zone = new Phaser.GameObjects.Zone(scene, gridX, gridY, weeks * PITCH, gridH + GAP).setOrigin(0).setInteractive();
  const calmDown = () => {
    mark.setVisible(false);
    clip(readout.setText(calm), room);
  };
  zone.on("pointermove", (_pointer: Phaser.Input.Pointer, x: number, y: number) => {
    const col = Math.floor(x / PITCH);
    const row = Math.floor(y / PITCH);
    const time = timeAt(col, row);
    if (col < 0 || col >= weeks || row < 0 || row > 6 || !shown(time)) return calmDown();
    const cellX = gridX + col * PITCH;
    const cellY = gridY + row * PITCH;
    mark.clear().fillStyle(SHADE).fillRect(cellX - LINE, cellY - LINE, CELL + LINE * 2, CELL + LINE * 2);
    mark.fillStyle(SHADES[level(countOn(time))]).fillRect(cellX, cellY, CELL, CELL).setVisible(true);
    clip(readout.setText(spoken(time, countOn(time))), room);
  });
  zone.on("pointerout", calmDown);

  box.add([skin, cells, mark, ...labels, legend, readout, zone]);
  return box.setSize(width, height);
}
