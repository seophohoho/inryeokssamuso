import * as Phaser from "phaser";
import type { ChatLine } from "./chat";
import { clip, outline, text } from "../ui/flow";
import { ACCENT, BARK, CREAM, INK, LINEN, SIZE, STONE } from "../ui/theme";

const MINE = "#f0c24a";
const SPACE = 9;
const LEAST = 160;

export function saying(scene: Phaser.Scene, { who, words, mine, at = "" }: ChatLine, width: number, loose = false) {
  const dress = (made: Phaser.GameObjects.Text) => (loose ? outline(made) : made);
  const stamp = text(scene, at, { size: SIZE.small, color: STONE });
  const left = at ? stamp.width + SPACE : 0;
  const name = clip(dress(text(scene, who && `${who}:`, { size: SIZE.small, color: loose ? (mine ? MINE : LINEN) : mine ? ACCENT : BARK })), width - left).setPosition(left, 0);
  const indent = who ? left + name.width + SPACE : 0;
  const under = width - indent < LEAST;
  const said = dress(text(scene, words, { size: SIZE.small, color: loose ? CREAM : INK, width: under ? width : width - indent })).setPosition(under ? 0 : indent, under ? name.height : 0);
  return new Phaser.GameObjects.Container(scene, 0, 0, [stamp, name, said]).setSize(width, said.y + said.height);
}
