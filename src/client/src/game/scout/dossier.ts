import * as Phaser from "phaser";
import type { StudentDetail } from "@shared/types/contracts";
import { placeOf, techNames } from "../board/parts";
import { HEIGHT, PX, WIDTH } from "../size";
import { Button } from "../ui/button";
import { clip, text } from "../ui/flow";
import { ACCENT, FADED, INK, IVORY, RIM, SHADE, SIZE, SOFT, TRACK } from "../ui/theme";

export type Recruit = Pick<
  StudentDetail,
  "user_id" | "nickname" | "photo_url" | "introduction" | "participation_status" | "campus" | "cohort" | "class_no" | "desired_roles" | "interest_domains" | "technologies"
>;

export type Mail = "sending" | "sent";

export interface Desk {
  mailOf(id: string): Mail | undefined;
  mail(id: string): Promise<string>;
}

const SHOW = "scout_show";
const EDGE = 72;
const COLUMN = { x: 288 * PX + EDGE, w: WIDTH - 288 * PX - EDGE * 2 };
const RIGHT = COLUMN.x + COLUMN.w;
const TAG = { size: 36, pad: 18, tall: 60, gap: 12 };
const SAY = { x: 36, w: 288 * PX - 72, foot: 48, pad: 36, step: 6, tail: 5, every: 34, big: 36, small: 24 };
const SEND = { y: 888, h: 108, size: 48 };
const NAME = { foot: 876, sizes: [144, 120, 96, 72, 48] };
const PLACE = 48;
const LABEL = 36;
const BLOCK = 30;
const FOOT = 1014;
const SEND_WORDS = "Mattermost 보내기";
const NONE = "소개를 아직 쓰지 않았습니다.";

export const FACE = { w: 288 * PX, h: HEIGHT };
const SLOT = { w: 288, h: 360, lift: 0.3, key: "face:", seam: ["#563829", "#21151a"] };

export function fold(made: Phaser.GameObjects.Text, most: number) {
  const lines = made.getWrappedText();
  if (lines.length <= most) return made;
  const kept = lines.slice(0, most);
  kept[most - 1] = kept[most - 1].replace(/.$/u, "").trimEnd() + "…";
  return made.setText(kept.join("\n"));
}

export const introOf = ({ introduction }: Recruit) => introduction?.trim() || NONE;

export async function loadFace(scene: Phaser.Scene, url: string) {
  const key = SLOT.key + url;
  if (scene.textures.exists(key)) return key;
  const image = new Image();
  image.src = url;
  await image.decode();
  if (scene.textures.exists(key)) return key;
  if (!scene.sys.isActive()) return null;
  const canvas = scene.textures.createCanvas(key, SLOT.w, SLOT.h)!;
  const { context } = canvas;
  const scale = Math.max(SLOT.w / image.width, SLOT.h / image.height);
  const wide = image.width * scale;
  const tall = image.height * scale;
  context.imageSmoothingEnabled = true;
  context.imageSmoothingQuality = "high";
  context.drawImage(image, Math.round((SLOT.w - wide) / 2), Math.round((SLOT.h - tall) * SLOT.lift), wide, tall);
  context.fillStyle = SLOT.seam[0];
  context.fillRect(SLOT.w - 3, 0, 2, SLOT.h);
  context.fillStyle = SLOT.seam[1];
  context.fillRect(SLOT.w - 1, 0, 1, SLOT.h);
  canvas.refresh();
  return key;
}

export function dropFaces(scene: Phaser.Scene) {
  for (const key of scene.textures.getTextureKeys()) if (key.startsWith(SLOT.key)) scene.textures.remove(key);
}

export function likeness(scene: Phaser.Scene, url?: string | null) {
  const made = new Phaser.GameObjects.Image(scene, 0, 0, SHOW, "portrait").setOrigin(0).setScale(PX);
  return url && scene.textures.exists(SLOT.key + url) ? made.setTexture(SLOT.key + url) : made;
}

function tags(scene: Phaser.Scene, names: string[], rows: number) {
  const box = new Phaser.GameObjects.Container(scene);
  if (!names.length) return box.add(text(scene, "-", { size: TAG.size, color: FADED })).setSize(COLUMN.w, TAG.tall);
  const pitch = TAG.tall + TAG.gap;
  const chip = (words: string) => {
    const label = clip(text(scene, words, { size: TAG.size }), COLUMN.w - TAG.pad * 2);
    const wide = label.width + TAG.pad * 2;
    return new Phaser.GameObjects.Container(scene, 0, 0, [
      new Phaser.GameObjects.Rectangle(scene, 0, 0, wide, TAG.tall, RIM).setOrigin(0),
      new Phaser.GameObjects.Rectangle(scene, PX, PX, wide - PX * 2, TAG.tall - PX * 2, TRACK).setOrigin(0),
      label.setPosition(TAG.pad, Math.round((TAG.tall - label.height) / 2)),
    ]).setSize(wide, TAG.tall);
  };
  const placed: Phaser.GameObjects.Container[] = [];
  let x = 0;
  let row = 0;
  for (const [i, name] of names.entries()) {
    const made = chip(name);
    const wraps = x > 0 && x + made.width > COLUMN.w;
    if (wraps && row + 1 >= rows) {
      made.destroy();
      let left = names.length - i;
      let more = chip(`+${left}`);
      while (placed.length && x + more.width > COLUMN.w && placed[placed.length - 1].y === row * pitch) {
        const last = placed.pop()!;
        x = last.x;
        last.destroy();
        left += 1;
        more.destroy();
        more = chip(`+${left}`);
      }
      placed.push(more.setPosition(x, row * pitch));
      break;
    }
    if (wraps) {
      x = 0;
      row += 1;
    }
    placed.push(made.setPosition(x, row * pitch));
    x += made.width + TAG.gap;
  }
  return box.add(placed).setSize(COLUMN.w, (row + 1) * pitch - TAG.gap);
}

function balloon(scene: Phaser.Scene, wide: number, tall: number, tip: number) {
  const { step, tail } = SAY;
  const rect = (x: number, y: number, w: number, h: number, color: number) => new Phaser.GameObjects.Rectangle(scene, x, y, w, h, color).setOrigin(0);
  const parts = [rect(step, 0, wide - step * 2, tall, SHADE), rect(0, step, wide, tall - step * 2, SHADE)];
  for (let k = 1; k <= tail; k++) parts.push(rect(tip - step * k, -step * (tail - k + 1), step * 2 * k, step, SHADE));
  parts.push(rect(step * 2, step, wide - step * 4, tall - step * 2, IVORY), rect(step, step * 2, wide - step * 2, tall - step * 4, IVORY));
  for (let k = 1; k < tail; k++) parts.push(rect(tip - step * k, -step * (tail - k), step * 2 * k, step, IVORY));
  parts.push(rect(tip - step * (tail - 1), 0, step * 2 * (tail - 1), step, IVORY));
  return parts;
}

export class Dossier extends Phaser.GameObjects.Container {
  readonly talk: Phaser.GameObjects.Container;
  readonly send: Button;
  private readonly face: Phaser.GameObjects.Image;
  private readonly said: Phaser.GameObjects.Text;
  private readonly words: string;
  private readonly note: Phaser.GameObjects.Text;
  private readonly hint: Phaser.GameObjects.Text;
  private typing: Phaser.Time.TimerEvent | null = null;

  constructor(
    scene: Phaser.Scene,
    private readonly recruit: Recruit,
    private readonly desk: Desk,
    hint: string,
  ) {
    super(scene);
    const sheet = new Phaser.GameObjects.Image(scene, 0, 0, SHOW, "dossier").setOrigin(0).setScale(PX);
    this.face = likeness(scene, recruit.photo_url);
    this.add([sheet, this.face]);

    const lines = (size: number) => text(scene, introOf(recruit), { size, bold: true, width: SAY.w - SAY.pad * 2, spacing: 9 });
    let said = lines(SAY.big);
    if (said.getWrappedText().length > 4) {
      said.destroy();
      said = fold(lines(SAY.small), 7);
    }
    this.said = said;
    this.words = said.getWrappedText().join("\n");
    const tall = Math.ceil((said.height + SAY.pad * 2) / SAY.step) * SAY.step;
    this.talk = new Phaser.GameObjects.Container(scene, SAY.x, HEIGHT - SAY.foot - tall, [...balloon(scene, SAY.w, tall, SAY.w / 2), said.setPosition(SAY.pad, SAY.pad).setText("")]);
    this.add(this.talk.setVisible(false));

    let y = EDGE;
    const block = (title: string, body: Phaser.GameObjects.Container) => {
      const label = text(scene, title, { color: FADED, bold: true });
      this.add(new Phaser.GameObjects.Container(scene, COLUMN.x, y, [label, body.setPosition(0, LABEL)]));
      y += LABEL + body.height + BLOCK;
    };
    block("기술 스택", tags(scene, techNames(recruit.technologies), 2));
    block("관심 분야", tags(scene, recruit.interest_domains, 1));
    block("희망 직무", tags(scene, recruit.desired_roles, 1));

    const nick = this.fit(recruit.nickname).setOrigin(1, 1).setPosition(RIGHT, NAME.foot);
    const place = text(scene, placeOf(recruit), { size: PLACE, bold: true, color: SOFT }).setOrigin(1, 1).setPosition(RIGHT, NAME.foot - nick.height);
    const rule = new Phaser.GameObjects.Rectangle(scene, COLUMN.x, place.y - place.height - 21, COLUMN.w, PX, 0xbcad98).setOrigin(0);
    this.add([rule, place, nick]);

    this.send = new Button(scene, SEND_WORDS, () => void this.mail(), { look: "main", width: COLUMN.w, height: SEND.h, size: SEND.size }).setPosition(COLUMN.x, SEND.y);
    this.hint = text(scene, hint, { size: SIZE.small, color: FADED });
    this.hint.setPosition(RIGHT - this.hint.width, FOOT);
    this.note = text(scene, "", { size: SIZE.small, color: ACCENT, bold: true }).setPosition(COLUMN.x, FOOT);
    this.add([this.send, this.note, this.hint]);
    this.dress();
  }

  wear(key: string) {
    this.face.setTexture(key);
  }

  speak(tick?: () => void) {
    if (this.typing || this.said.text === this.words) return;
    let shown = 0;
    this.talk.setVisible(true);
    this.typing = this.scene.time.addEvent({
      delay: SAY.every,
      loop: true,
      callback: () => {
        shown += 1;
        while (shown < this.words.length && !this.words[shown - 1].trim()) shown += 1;
        this.said.setText(this.words.slice(0, shown));
        tick?.();
        if (shown >= this.words.length) this.hush();
      },
    });
  }

  hush() {
    if (!this.typing) return false;
    this.typing.remove();
    this.typing = null;
    this.said.setText(this.words);
    return true;
  }

  private fit(nickname: string) {
    const [first, ...smaller] = NAME.sizes;
    let made = text(this.scene, nickname, { size: first, bold: true, color: INK });
    for (const size of smaller) {
      if (made.width <= COLUMN.w) break;
      made.destroy();
      made = text(this.scene, nickname, { size, bold: true, color: INK });
    }
    return clip(made, COLUMN.w);
  }

  private dress(words = "") {
    const mail = this.desk.mailOf(this.recruit.user_id);
    const busy = this.recruit.participation_status !== "SEEKING";
    this.send.setWords(mail === "sending" ? "보내는 중입니다" : mail === "sent" ? "보냈습니다" : SEND_WORDS).setOff(busy || mail !== undefined);
    clip(this.note.setText(words || (busy && !mail ? "지금은 팀 제안을 받지 않습니다." : "")), COLUMN.w - this.hint.width - 24);
  }

  private async mail() {
    const sending = this.desk.mail(this.recruit.user_id);
    this.dress();
    const words = await sending;
    if (this.scene) this.dress(words);
  }
}
