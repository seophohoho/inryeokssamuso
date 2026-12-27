import type * as Phaser from "phaser";
import { realtime } from "../realtime";
import type { ClosetFile } from "../character/closet";
import { motorOf, type Motor } from "../sounds";
import { levelOf, type Options } from "./options";

const EARSHOT = 288;
const HEARD = 4;
const USUAL = 208;
const HOLD = 120;
const RISE = 1400;
const FALL = 700;
const PEDAL = 100;
const QUIET = 0.01;

export interface Rider {
  id: string;
  vehicle: string | null;
  far: number;
  moving: boolean;
  hoof: number | null;
}

export const nearest = (riders: Rider[]) => riders.filter(({ far }) => far < EARSHOT).sort((a, b) => a.far - b.far).slice(0, HEARD);
export const fading = (far: number) => (1 - far / EARSHOT) ** 2;

class Engine {
  private still = 0;
  private rev = 0;
  private gas = 0;

  constructor(
    readonly vehicle: string,
    private readonly motor: Motor,
    private readonly pitch: number,
  ) {}

  get isQuiet() {
    return this.still >= HOLD && this.gas < QUIET;
  }

  turn(moving: boolean, volume: number, ms: number) {
    this.still = moving ? 0 : this.still + ms;
    const isRunning = this.still < HOLD;
    this.rev = isRunning ? Math.min(1, this.rev + ms / RISE) : Math.max(0, this.rev - ms / FALL);
    this.gas += ((isRunning ? 1 : 0) - this.gas) * (1 - Math.exp(-ms / PEDAL));
    this.motor.turn(this.rev, this.pitch, volume * this.gas);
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
    const isRunning = ({ id, vehicle, moving }: Rider) => (moving || this.engines.has(id)) && this.hasEngine(vehicle);
    const heard = level ? nearest(riders.filter(isRunning)) : [];
    for (const [id, engine] of this.engines) if (!heard.some((rider) => rider.id === id && rider.vehicle === engine.vehicle)) this.drop(id);
    for (const { id, vehicle, far, moving } of heard) {
      const engine = this.engines.get(id) ?? (moving ? this.start(id, vehicle!) : null);
      engine?.turn(moving, level * fading(far), ms);
      if (engine?.isQuiet) this.drop(id);
    }
  }

  stop() {
    for (const id of [...this.engines.keys()]) this.drop(id);
  }

  private start(id: string, vehicle: string) {
    const motor = motorOf(this.scene);
    if (!motor) return null;
    const speeds: Record<string, number> = realtime.ride_speeds_px_per_s;
    const engine = new Engine(vehicle, motor, speeds[vehicle] / USUAL);
    this.engines.set(id, engine);
    return engine;
  }

  private drop(id: string) {
    this.engines.get(id)?.stop();
    this.engines.delete(id);
  }

  private hasEngine(vehicle: string | null) {
    return !!this.closet.items.vehicle.find(({ name }) => name === vehicle)?.smoke;
  }
}
