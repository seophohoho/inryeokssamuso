import type * as Phaser from "phaser";
import { realtime } from "../realtime";
import type { ClosetFile } from "../character/closet";
import { motorOf, type EngineKind, type Motor } from "../sounds";
import { levelOf, type Options } from "./options";

const EARSHOT = 288;
const HEARD = 4;
const QUICK = 240;
const USUAL: Record<EngineKind, number> = { car: 208, sports: 272, bike: 224 };
const GEARS = [[0, 0.15], [900, 0.95], [1030, 0.7], [2000, 1]] as const;
const HOLD = 120;
const RISE = 80;
const FALL = 220;
const PEDAL = 90;

const near = (from: number, to: number, ms: number, span: number) => from + (to - from) * (1 - Math.exp(-ms / span));

export interface Rider {
  id: string;
  vehicle: string | null;
  far: number;
  moving: boolean;
}

function revAt(ms: number) {
  const next = GEARS.findIndex(([at]) => at > ms);
  if (next < 0) return 1;
  const [[from, low], [to, high]] = [GEARS[next - 1], GEARS[next]];
  return low + ((high - low) * (ms - from)) / (to - from);
}

class Engine {
  private ran = 0;
  private idle = HOLD;
  private rev = 0;
  private gas = 0;

  constructor(
    readonly vehicle: string,
    private readonly motor: Motor,
    private readonly pitch: number,
  ) {}

  turn(moving: boolean, volume: number, ms: number) {
    this.idle = moving ? 0 : this.idle + ms;
    const isRunning = this.idle < HOLD;
    this.ran = isRunning ? this.ran + ms : 0;
    const goal = isRunning ? revAt(this.ran) : 0;
    this.rev = near(this.rev, goal, ms, goal > this.rev ? RISE : FALL);
    this.gas = near(this.gas, isRunning ? 1 : 0, ms, isRunning ? PEDAL : FALL);
    this.motor.turn(this.rev, this.gas, this.pitch, volume);
  }

  stop() {
    this.motor.stop();
  }
}

export class Engines {
  private readonly engines = new Map<string, Engine>();

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly options: Options,
    private readonly closet: ClosetFile,
  ) {}

  update(riders: Rider[], ms: number) {
    const level = levelOf(this.options, "effect");
    const heard = level ? riders.filter(({ vehicle, far }) => far < EARSHOT && this.kindOf(vehicle)).sort((a, b) => a.far - b.far).slice(0, HEARD) : [];
    for (const [id, engine] of this.engines) {
      if (heard.some((rider) => rider.id === id && rider.vehicle === engine.vehicle)) continue;
      engine.stop();
      this.engines.delete(id);
    }
    for (const { id, vehicle, far, moving } of heard) {
      const engine = this.engines.get(id) ?? this.start(id, vehicle!);
      engine?.turn(moving, level * (1 - far / EARSHOT) ** 2, ms);
    }
  }

  stop() {
    for (const engine of this.engines.values()) engine.stop();
    this.engines.clear();
  }

  private start(id: string, vehicle: string) {
    const kind = this.kindOf(vehicle)!;
    const motor = motorOf(this.scene, kind);
    if (!motor) return null;
    const engine = new Engine(vehicle, motor, this.speedOf(vehicle) / USUAL[kind]);
    this.engines.set(id, engine);
    return engine;
  }

  private kindOf(vehicle: string | null): EngineKind | null {
    const item = this.closet.items.vehicle.find(({ name }) => name === vehicle);
    if (!item?.smoke) return null;
    if (item.slim) return "bike";
    return this.speedOf(item.name) >= QUICK ? "sports" : "car";
  }

  private speedOf(vehicle: string) {
    const speeds: Record<string, number> = realtime.ride_speeds_px_per_s;
    return speeds[vehicle];
  }
}
