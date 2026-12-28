import * as Phaser from "phaser";
import type { Weather } from "@shared/types/contracts";
import type { TimeOfDay } from "@/shared/timeOfDay";
import { realtime } from "../realtime";
import { WIDTH } from "../size";
import { click } from "../sounds";
import { icon, text, type Node } from "../ui/flow";
import { hintOver } from "../ui/hint";
import { Skin } from "../ui/skin";
import { SIZE, SOFT } from "../ui/theme";
import { seasonOf, type Season } from "../world/season";

const EDGE = 24;
const DIAL = 78;
const BOARD = 210;
const WIDE = DIAL + BOARD;
const PLANK = 228;
const SIDE = WIDE - PLANK;
const RIM = 9;
const ROW = 39;
const FACE = 60;
const CHAIN = 12;
const HANG = 24;
const PAD = 12;
const SPACE = 9;
const TOP = RIM * 4 + ROW * 3;
const LOW = TOP + CHAIN;
const TALL = LOW + RIM * 2 + ROW * 2 + 6;

export const STATUS_AREA = { x: WIDTH - EDGE - WIDE, y: EDGE, wide: WIDE, tall: TALL };

const TIMES: Record<TimeOfDay, string> = { sunrise: "일출", day: "낮", sunset: "일몰", night: "밤" };
const SEASONS: Record<Season, string> = { spring: "봄", summer: "여름", autumn: "가을", winter: "겨울" };
const WEATHERS: Record<Weather["kind"], string> = { clear: "맑음", cloudy: "구름 조금", overcast: "흐림", fog: "안개", rain: "비", snow: "눈", storm: "천둥번개" };
const STARLIT: Weather["kind"][] = ["clear", "cloudy"];
const DAWN = 5 * 60;
const DAY = 24 * 60;
const STEP = 30;
const DATE = new Intl.DateTimeFormat("ko-KR", { month: "long", day: "numeric", weekday: "short" });
const TIME = new Intl.DateTimeFormat("ko-KR", { hour: "numeric", minute: "2-digit", hour12: true });

const stepOf = (now: Date) => Math.floor(((now.getHours() * 60 + now.getMinutes() - DAWN + DAY) % DAY) / STEP);

export class Status {
  private readonly box: Phaser.GameObjects.Container;
  private readonly hand: Phaser.GameObjects.Image;
  private readonly face: Phaser.GameObjects.Image;
  private readonly sky: Phaser.GameObjects.Image;
  private readonly leaf: Phaser.GameObjects.Image;
  private readonly date: Phaser.GameObjects.Text;
  private readonly clock: Phaser.GameObjects.Text;
  private readonly place: Phaser.GameObjects.Text;
  private readonly points: Phaser.GameObjects.Text;
  private readonly unit: Phaser.GameObjects.Text;
  private time: TimeOfDay = "day";
  private season: Season = "spring";
  private forecast = "날씨를 받는 중";
  private minute = "";
  private shown = "";

  constructor(
    private readonly scene: Phaser.Scene,
    frame: Phaser.GameObjects.Container,
    openSource: () => void,
  ) {
    this.box = new Phaser.GameObjects.Container(scene, STATUS_AREA.x, STATUS_AREA.y);
    frame.add(this.box);
    const [first, second, third] = [0, 1, 2].map((i) => RIM + i * (ROW + RIM));
    const low = [LOW + RIM, LOW + RIM + ROW + 6];
    const inside = BOARD - RIM * 2;
    const left = DIAL + RIM;
    for (const [x, y, wide, tall] of [[0, 0, WIDE, LOW], [SIDE, LOW, PLANK, TALL - LOW]]) {
      this.box.add(new Phaser.GameObjects.Zone(scene, x, y, wide, tall).setOrigin(0).setInteractive({ cursor: "default" }));
    }
    for (const x of [DIAL + HANG, WIDE - HANG - 15]) this.put(icon(scene, "chain"), x, TOP - 6);
    this.skin("board", DIAL, 0, BOARD, TOP);
    this.skin("board", SIDE, LOW, PLANK, TALL - LOW);
    this.skin("card", left, first, inside, ROW);
    this.skin("card", left, third, inside, ROW);
    for (const y of low) this.skin("card", SIDE + RIM, y, PLANK - RIM * 2, ROW);
    this.put(icon(scene, "dial"), 0, 0);
    this.hand = this.put(icon(scene, "hand_0"), 0, 0);
    [this.face, this.sky, this.leaf] = ["time_day", "weather_unknown", "season_spring"].map((name, i) =>
      this.put(icon(scene, name), left + i * (FACE + 6), second).setInteractive({ cursor: "default" }),
    ) as [Phaser.GameObjects.Image, Phaser.GameObjects.Image, Phaser.GameObjects.Image];
    this.sky.setInteractive({ cursor: "pointer" }).on("pointerup", () => {
      click(scene);
      openSource();
    });
    hintOver(this.face, frame, () => TIMES[this.time], { left: STATUS_AREA.x });
    hintOver(this.sky, frame, () => this.forecast, { left: STATUS_AREA.x, more: "Weather data by Open-Meteo.com" });
    hintOver(this.leaf, frame, () => SEASONS[this.season], { left: STATUS_AREA.x });
    this.date = this.write(left + inside / 2, first);
    this.clock = this.write(left + inside / 2, third);
    const coin = this.lay(icon(scene, "coin"), SIDE + RIM + PAD, low[1]);
    const pin = this.lay(icon(scene, "marker", 2), 0, low[0]);
    pin.x = coin.x + Math.round((coin.displayWidth - pin.displayWidth) / 2);
    const start = coin.x + coin.displayWidth + SPACE;
    this.place = this.write(start, low[0], 0);
    this.points = this.write(start, low[1], 0);
    this.unit = this.lay(text(scene, "P", { size: SIZE.small, color: SOFT }), start, low[1]);
  }

  show(place: string, points: number, time: TimeOfDay, weather: Weather | null) {
    const now = new Date();
    const minute = now.toString().slice(0, 21);
    if (minute !== this.minute) {
      this.minute = minute;
      this.hand.setFrame(`hand_${stepOf(now)}`);
      this.date.setText(DATE.format(now));
      this.clock.setText(TIME.format(now));
      this.season = seasonOf(now);
      this.leaf.setFrame(`season_${this.season}`);
    }
    const shown = [place, points, time, weather?.kind, weather?.temperature].join("\n");
    if (shown === this.shown) return;
    this.shown = shown;
    this.time = time;
    this.face.setFrame(`time_${time}`);
    if (weather) {
      const { kind, temperature } = weather;
      this.forecast = `${realtime.weather.place} ${WEATHERS[kind]} ${temperature}°`;
      this.sky.setFrame(`weather_${kind}${time === "night" && STARLIT.includes(kind) ? "_night" : ""}`);
    }
    this.place.setText(place);
    this.points.setText(points.toLocaleString("ko-KR"));
    this.unit.x = this.points.x + this.points.width + 6;
  }

  private put<T extends Node>(part: T, x: number, y: number) {
    this.box.add(part.setPosition(x, y));
    return part;
  }

  private skin(look: string, x: number, y: number, wide: number, tall: number) {
    return this.put(new Skin(this.scene, look, wide, tall), x, y);
  }

  private lay<T extends Node>(part: T, x: number, top: number) {
    return this.put(part, x, top + Math.round((ROW - part.displayHeight) / 2));
  }

  private write(x: number, top: number, lean = 0.5) {
    return this.lay(text(this.scene, "", { bold: true }).setOrigin(lean, 0), x, top);
  }
}
