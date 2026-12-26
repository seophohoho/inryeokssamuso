import * as Phaser from "phaser";
import type { ParticipationStatus, StudentDetail, VoteValue } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { closetFile } from "../assets";
import { placeOf } from "../board/parts";
import type { Look } from "../character/look";
import { bringSheets, sheetKeys } from "../character/sheets";
import { voteFor } from "../data/popularity";
import { HEIGHT, WIDTH } from "../size";
import { Button } from "../ui/button";
import { clip, text } from "../ui/flow";
import { openPopup, type PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import { ACCENT, CREAM, SIZE, SOFT } from "../ui/theme";
import type { World } from "../world/world";

const W = 780;
const H = 516;
const X = (WIDTH - W) / 2;
const Y = (HEIGHT - H) / 2;
const PAD = 30;
const LINE = Y + 36;
const TOP = Y + 96;
const SHUT = 48;
const DOLL = { w: 216, h: 270, scale: 4, floor: 9 };
const PLATE = { y: TOP + DOLL.h + 6, h: 48 };
const TURN = { y: PLATE.y + PLATE.h + 9, w: 54, h: 54 };
const LEFT = X + PAD;
const RIGHT = X + W - PAD;
const SIDE = LEFT + DOLL.w + 24;
const MORE = { w: 192, h: 54 };
const ROW = { y: TOP + 69, h: 57, step: 66, label: 126 };
const VOTE = 45;
const INSIDE = 15;
const TEAM: Record<ParticipationStatus, string> = { SEEKING: "구하는 중", IN_TEAM: "있음", NOT_SEEKING: "구하지 않음" };

export interface Met {
  userId: string;
  nickname: string;
  look: Look;
}

function drawDoll(popup: PopupScene, box: Phaser.GameObjects.Container, look: Look) {
  const closet = closetFile(popup);
  const { directions, animations } = closet.shape;
  let side = 0;
  const pose = () => animations[`idle_${directions[side]}`].frames[0];
  const draw = async () => {
    await bringSheets(popup, closet, look);
    if (!box.scene) return;
    for (const key of sheetKeys(popup, closet, look)) box.add(new Phaser.GameObjects.Image(popup, 0, 0, key, pose()).setOrigin(0).setScale(DOLL.scale));
  };
  void draw();
  return (step: number) => {
    side = (side + step + directions.length) % directions.length;
    for (const image of box.list as Phaser.GameObjects.Image[]) image.setFrame(pose());
  };
}

export function openCard(scene: Phaser.Scene, world: World, { userId, nickname, look }: Met, more: (student: StudentDetail) => void) {
  world.met = look;
  const build = (popup: PopupScene) => {
    const { frame } = popup;
    const { frame_width: w, frame_height: h } = closetFile(popup).shape;
    const vote = voteFor(world.link, userId);
    let student: StudentDetail | null = null;

    const title = text(popup, "캐릭터 정보", { size: SIZE.title, bold: true }).setOrigin(0, 0.5).setPosition(LEFT, LINE);
    const shut = new Button(popup, "", () => popup.close(), { icon: "close", width: SHUT, height: SHUT }).setPosition(RIGHT - SHUT, LINE - SHUT / 2);
    const doll = new Phaser.GameObjects.Container(popup, LEFT + (DOLL.w - w * DOLL.scale) / 2, TOP + DOLL.h - DOLL.floor - h * DOLL.scale);
    const name = clip(text(popup, nickname, { bold: true, color: CREAM }), DOLL.w - INSIDE * 2);
    name.setPosition(LEFT + Math.round((DOLL.w - name.width) / 2), PLATE.y + Math.round((PLATE.h - name.height) / 2));
    const rotate = drawDoll(popup, doll, look);
    const left = new Button(popup, "", () => rotate(1), { icon: "back", width: TURN.w, height: TURN.h }).setPosition(LEFT, TURN.y);
    const right = new Button(popup, "", () => rotate(-1), { icon: "next", width: TURN.w, height: TURN.h }).setPosition(LEFT + DOLL.w - TURN.w, TURN.y);
    const hint = text(popup, "돌려 보기", { size: SIZE.small });
    hint.setPosition(LEFT + Math.round((DOLL.w - hint.width) / 2), TURN.y + Math.round((TURN.h - hint.height) / 2));
    const note = text(popup, "", { size: SIZE.small, bold: true, color: ACCENT, width: RIGHT - SIDE }).setOrigin(0, 0.5).setPosition(SIDE, TURN.y + TURN.h / 2);
    frame.add([
      new Skin(popup, "window", W, H).setPosition(X, Y).setInteractive({ cursor: "default" }),
      title,
      shut,
      new Skin(popup, "stage", DOLL.w, DOLL.h).setPosition(LEFT, TOP),
      doll,
      new Skin(popup, "main", DOLL.w, PLATE.h).setPosition(LEFT, PLATE.y),
      name,
      left,
      right,
      hint,
      note,
    ]);

    const row = (i: number, label: string, room = 0) => {
      const y = ROW.y + i * ROW.step;
      const x = SIDE + ROW.label;
      const wide = RIGHT - x;
      const mark = text(popup, label, { bold: true, color: SOFT });
      const value = text(popup, "");
      const centre = (made: Phaser.GameObjects.Text) => y + Math.round((ROW.h - made.height) / 2);
      mark.setPosition(SIDE + Math.round((ROW.label - mark.width) / 2), centre(mark));
      value.setPosition(x + INSIDE, centre(value));
      frame.add([new Skin(popup, "tag", ROW.label, ROW.h).setPosition(SIDE, y), new Skin(popup, "card", wide, ROW.h).setPosition(x, y), mark, value]);
      return (words: string) => clip(value.setText(words), wide - INSIDE * 2 - room);
    };
    const place = row(0, "소속");
    const role = row(1, "희망 직무");
    const team = row(2, "팀");
    const fame = row(3, "인기도", VOTE * 2 + INSIDE);

    const detail = new Button(popup, "자세히 보기", () => {
      if (!student) return;
      popup.close();
      more(student);
    }, { look: "main", width: MORE.w, height: MORE.h, off: true }).setPosition(RIGHT - MORE.w, TOP);
    const press = (icon: string, wear: "main" | "red", value: VoteValue) =>
      new Button(popup, "", () => void cast(value), { look: wear, icon, paint: CREAM, width: VOTE, height: VOTE, off: true });
    const voteY = ROW.y + ROW.step * 3 + (ROW.h - VOTE) / 2;
    const up = press("up", "main", 1).setPosition(RIGHT - VOTE * 2 - 12, voteY);
    const down = press("down", "red", -1).setPosition(RIGHT - VOTE - 6, voteY);
    frame.add([detail, up, down]);
    const lock = (off: boolean) => [detail, up, down].forEach((button) => button.setOff(off));

    const cast = async (value: VoteValue) => {
      if (!student) return;
      lock(true);
      let words = value > 0 ? "인기도를 1 올렸습니다." : "인기도를 1 내렸습니다.";
      try {
        student.popularity = await vote(value);
      } catch (error) {
        words = describeError(error).message;
      }
      if (!note.scene) return;
      fame(String(student.popularity));
      note.setText(words);
      lock(false);
    };
    const load = async () => {
      try {
        const found = await world.guild.student(userId);
        if (!note.scene) return;
        student = found;
        place(placeOf(found));
        role(found.desired_roles.join(", ") || "-");
        team(TEAM[found.participation_status]);
        fame(String(found.popularity));
        lock(false);
      } catch (error) {
        if (note.scene) note.setText(describeError(error).message);
      }
    };
    void load();
  };
  openPopup(scene, build, () => (world.met = null));
}
