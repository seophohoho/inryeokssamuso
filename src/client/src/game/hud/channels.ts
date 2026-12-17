import * as Phaser from "phaser";
import realtime from "@shared/config/realtime.json";
import { SAMPLE_CROWD } from "../data/sample";
import { icon, text } from "../ui/flow";
import { openPopup } from "../ui/popup";
import { Skin } from "../ui/skin";
import { onTap } from "../ui/tap";
import { INK, SIZE, SOFT } from "../ui/theme";

const WIDE = 450;
const HEAD = 99;
const ROW = 60;
const EDGE = 18;

export function openChannels(scene: Phaser.Scene, { right, bottom }: { right: number; bottom: number }, now: number, done: (channel: number) => void) {
  openPopup(scene, (popup) => {
    const tall = HEAD + realtime.channel_count * ROW + EDGE;
    const x = right - WIDE;
    const y = bottom - tall;
    const back = new Skin(popup, "panel", WIDE, tall).setPosition(x, y).setInteractive({ cursor: "default" });
    const title = text(popup, "채널 변경", { size: SIZE.body, bold: true }).setPosition(x + 33, y + 21);
    const note = text(popup, "견본 인원입니다.", { size: SIZE.small, color: SOFT }).setPosition(x + 33, y + 60);
    popup.frame.add([back, title, note]);
    for (let channel = 1; channel <= realtime.channel_count; channel++) {
      const top = y + HEAD + (channel - 1) * ROW;
      const here = channel === now;
      const count = SAMPLE_CROWD[channel - 1] + (here ? 1 : 0);
      const full = !here && count >= realtime.channel_capacity;
      const row = new Skin(popup, here ? "slot_on" : "slot", WIDE - EDGE * 2, ROW - 6).setPosition(x + EDGE, top);
      const name = text(popup, `${channel}채널`, { bold: true, color: full ? SOFT : INK });
      const state = text(popup, full ? "가득 참" : `${count} / ${realtime.channel_capacity}명`, { size: SIZE.small, color: full ? SOFT : INK });
      name.setPosition(x + EDGE + 51, top + Math.round((ROW - 6 - name.height) / 2));
      state.setPosition(x + WIDE - EDGE - 18 - state.width, top + Math.round((ROW - 6 - state.height) / 2));
      popup.frame.add([row, name, state]);
      if (here) popup.frame.add(icon(popup, "tick").setPosition(x + EDGE + 15, top + 18));
      if (full) name.setAlpha(0.6);
      if (full || here) continue;
      row.on("pointerover", () => row.dress("slot_hover"));
      row.on("pointerout", () => row.dress("slot"));
      onTap(row, () => {
        popup.close();
        done(channel);
      });
    }
  });
}
