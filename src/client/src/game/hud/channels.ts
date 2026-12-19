import * as Phaser from "phaser";
import realtime from "@shared/config/realtime.json";
import type { Channel } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { fetchChannels } from "../net/channels";
import { HEIGHT, WIDTH } from "../size";
import { icon, text } from "../ui/flow";
import { openPopup, type PopupScene } from "../ui/popup";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import { INK, SIZE, SOFT } from "../ui/theme";

const WIDE = 450;
const HEAD = 99;
const ROW = 60;
const EDGE = 18;

export const centered = () => ({
  right: Math.round((WIDTH + WIDE) / 2),
  bottom: Math.round((HEIGHT + HEAD + realtime.channel_count * ROW + EDGE) / 2),
});

interface Picker {
  at: { right: number; bottom: number };
  title: string;
  now: number;
  done: (channel: number) => void;
  note?: string;
  sticky?: boolean;
}

function draw(popup: PopupScene, { at, now, done }: Picker, items: Channel[]) {
  const x = at.right - WIDE;
  const first = at.bottom - realtime.channel_count * ROW - EDGE;
  items.forEach(({ channel_no, user_count, capacity }, i) => {
    const top = first + i * ROW;
    const here = channel_no === now;
    const full = !here && user_count >= capacity;
    const row = new Skin(popup, here ? "slot_on" : "slot", WIDE - EDGE * 2, ROW - 6).setPosition(x + EDGE, top);
    const name = text(popup, `${channel_no}채널`, { bold: true, color: full ? SOFT : INK });
    const state = text(popup, full ? "가득 참" : `${user_count} / ${capacity}명`, { size: SIZE.small, color: full ? SOFT : INK });
    name.setPosition(x + EDGE + 51, top + Math.round((ROW - 6 - name.height) / 2));
    state.setPosition(x + WIDE - EDGE - 18 - state.width, top + Math.round((ROW - 6 - state.height) / 2));
    popup.frame.add([row, name, state]);
    if (here) popup.frame.add(icon(popup, "tick").setPosition(x + EDGE + 15, top + 18));
    if (full) name.setAlpha(0.6);
    if (full || here) return;
    row.on("pointerover", () => row.dress("slot_hover"));
    row.on("pointerout", () => row.dress("slot"));
    onTap(row, () => {
      popup.close(true);
      done(channel_no);
    });
  });
}

export function openChannels(scene: Phaser.Scene, picker: Picker) {
  const { at, title, note = "", sticky } = picker;
  openPopup(scene, (popup) => {
    const tall = HEAD + realtime.channel_count * ROW + EDGE;
    const x = at.right - WIDE;
    const y = at.bottom - tall;
    const back = new Skin(popup, "panel", WIDE, tall).setPosition(x, y).setInteractive({ cursor: "default" });
    const head = text(popup, title, { size: SIZE.body, bold: true }).setPosition(x + 33, y + 21);
    const under = text(popup, "인원을 불러오는 중입니다.", { size: SIZE.small, color: SOFT }).setPosition(x + 33, y + 60);
    popup.frame.add([back, head, under]);
    const { frame } = popup;
    const load = async () => {
      try {
        const items = await fetchChannels();
        if (popup.frame !== frame || !under.scene) return;
        under.setText(note);
        draw(popup, picker, items);
      } catch (error) {
        if (popup.frame !== frame || !under.scene) return;
        under.setText(`${describeError(error).message} 눌러서 다시 시도`).setInteractive({ cursor: "pointer" });
        under.once("pointerup", () => {
          popup.close(true);
          openChannels(scene, picker);
        });
      }
    };
    void load();
  }, undefined, sticky);
}
