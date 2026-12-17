import * as Phaser from "phaser";
import type { ChatLine } from "../data/sample";
import { outline, text } from "../ui/flow";
import { CREAM, DUST, PARCHMENT, SIZE } from "../ui/theme";

const MINE = "#f0c24a";

export function saying(scene: Phaser.Scene, { who, words, mine }: ChatLine, width: number, loose = false) {
  const dress = (made: Phaser.GameObjects.Text) => (loose ? outline(made) : made);
  const name = dress(text(scene, who && `${who}:`, { size: SIZE.small, color: mine ? MINE : loose ? PARCHMENT : DUST }));
  const indent = who ? name.width + 9 : 0;
  const said = dress(text(scene, words, { size: SIZE.small, color: CREAM, width: width - indent })).setPosition(indent, 0);
  return new Phaser.GameObjects.Container(scene, 0, 0, [name, said]).setSize(width, said.height);
}
