import type * as Phaser from "phaser";
import { assetUrl } from "./assets";
import { levelOf, type Options } from "./world/options";

const NAMES = [
  "work", "ticket", "drop", "pod", "tick", "spark", "open", "beam", "spin_1", "spin_10",
  "land_blank", "land_common", "land_rare", "land_epic", "land_legendary",
  "fanfare_blank", "fanfare_common", "fanfare_rare", "fanfare_epic", "fanfare_legendary",
] as const;
export const SCOUT = [
  "scout_tense", "scout_theme", "scout_crash", "scout_rustle", "scout_whip", "scout_tear", "scout_rip", "scout_flap", "scout_beam",
  "scout_fall", "scout_spot", "scout_land", "scout_slam", "scout_blip", "scout_chime", "scout_cut", "scout_turn", "scout_fail",
] as const;
export const CLICK = "ui_click" as const;
const ENGINE = "engine" as const;
const HOOF = "hoof" as const;
export const EFFECTS = [CLICK, ENGINE, HOOF] as const;
const CUE = "click";
const UNLOCKED = "unlocked";
const BEAT = 4;
const MURMUR = 0.4;
const STEP = 0.14;
const LEAD = 0.25;
const ROAR = 0.36;
const LOWEST = 0.46;
const GLIDE = 0.04;
const FADE = 0.3;
const LAP = 3;
const CLOP = 0.4;
const SPANS = { scout_tense: 5.581406, scout_theme: 14.545465, scout_tear: 0.9 };

export type SoundName = (typeof NAMES)[number] | (typeof SCOUT)[number] | (typeof EFFECTS)[number];

export interface Loop {
  turn: (amount: number) => void;
  stop: () => void;
}

export interface Motor {
  turn: (rev: number, pitch: number, volume: number) => void;
  stop: () => void;
}

const keyOf = (name: SoundName) => `sound:${name}`;
const fileOf = (name: SoundName) => assetUrl(`sounds/${name}.mp3`);

export function queueSounds(scene: Phaser.Scene, options: Options) {
  const names: SoundName[] = [...(levelOf(options, "sound") ? SCOUT : []), ...(levelOf(options, "effect") ? EFFECTS : [])];
  for (const name of names) scene.load.audio(keyOf(name), fileOf(name));
}

export const click = ({ game }: Pick<Phaser.Scene, "game">, gain = 1) => void game.events.emit(CUE, gain);

export function babble(scene: Phaser.Scene, letters: number) {
  if (letters % BEAT === 1) click(scene, MURMUR);
}

export function playClicks(scene: Phaser.Scene, options: Options) {
  const { game, sound } = scene;
  const speaker = new Speaker(scene, options);
  game.events.on(CUE, (gain: number) => {
    if (!sound.locked) speaker.play(CLICK, 0, gain);
    else if (gain === 1 && !sound.listenerCount(UNLOCKED)) sound.once(UNLOCKED, () => speaker.play(CLICK));
  });
}

export function motorOf({ cache, sound }: Phaser.Scene): Motor | null {
  const buffer: AudioBuffer | undefined = cache.audio.get(keyOf(ENGINE));
  if (!buffer || sound.locked || !("context" in sound)) return null;
  const { context, destination } = sound;
  const source = context.createBufferSource();
  const out = context.createGain();
  Object.assign(source, { buffer, loop: true, loopStart: LEAD, loopEnd: LEAD + LAP });
  source.playbackRate.value = LOWEST;
  out.gain.value = 0;
  source.connect(out).connect(destination);
  source.start(0, LEAD + Math.random() * LAP);
  const glide = (param: AudioParam, value: number) => param.setTargetAtTime(value, context.currentTime, GLIDE);
  return {
    turn: (rev, pitch, volume) => {
      glide(source.playbackRate, pitch * LOWEST ** (1 - rev));
      glide(out.gain, volume * STEP * ROAR);
    },
    stop: () => {
      out.gain.cancelScheduledValues(context.currentTime);
      glide(out.gain, 0);
      source.stop(context.currentTime + FADE);
    },
  };
}

export class Speaker {
  constructor(
    private readonly scene: Phaser.Scene,
    private readonly options: Options,
  ) {}

  load(...names: SoundName[]) {
    const { cache, load } = this.scene;
    if (!names.length && !levelOf(this.options, "sound")) return;
    for (const name of names.length ? names : NAMES) if (!cache.audio.exists(keyOf(name))) load.audio(keyOf(name), fileOf(name));
    load.start();
  }

  play(name: SoundName, detune = 0, gain = 1, key: "sound" | "effect" = name === CLICK ? "effect" : "sound") {
    const volume = levelOf(this.options, key) * STEP * gain;
    if (volume && this.scene.cache.audio.exists(keyOf(name))) this.scene.sound.play(keyOf(name), { volume, detune });
  }

  clop(take: number, detune: number, gain: number) {
    const volume = levelOf(this.options, "effect") * STEP * gain;
    if (!volume || !this.scene.cache.audio.exists(keyOf(HOOF))) return;
    this.scene.sound.play(keyOf(HOOF), { name: `clop_${take}`, start: take * CLOP, duration: CLOP, config: { volume, detune } });
  }

  loop(name: keyof typeof SPANS, gain = 1): Loop | null {
    const volume = levelOf(this.options, "sound") * STEP * gain;
    if (!volume || !this.scene.cache.audio.exists(keyOf(name))) return null;
    const sound = this.scene.sound.add(keyOf(name));
    sound.addMarker({ name: "span", start: LEAD, duration: SPANS[name], config: { loop: true, volume } });
    sound.play("span");
    return {
      turn: (amount) => sound.setVolume(volume * amount),
      stop: () => sound.destroy(),
    };
  }

  stop(...names: SoundName[]) {
    for (const name of names.length ? names : NAMES) this.scene.sound.removeByKey(keyOf(name));
  }
}
