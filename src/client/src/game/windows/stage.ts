import * as Phaser from "phaser";
import { cutOf, type ClosetFile, type VehicleItem } from "../character/closet";
import { rideOf, type Look } from "../character/look";
import { bringPet, bringSheets, dropSheets, petFile, rideKey, sheetKeys } from "../character/sheets";
import { Button } from "../ui/button";
import { text } from "../ui/flow";
import { Skin } from "../ui/skin";
import { MAIN, PAD, type WindowScene } from "../ui/window";

const SCALE = 5;
const FLOOR = 18;
const GEAR = { scale: 8, views: ["laptop", "laptop_screen"] };
const RIDE = { scale: 4, up: 24 };
const PET = { scale: 8, up: 36 };

export type Showing = "wear" | "gear" | "ride" | "pet";

export const LEFT = MAIN.x + PAD;
export const TOP = MAIN.y + 6;
export const STAGE = { w: 276, h: 339 };
export const UNDER = TOP + STAGE.h + 84;
const SPACE = 30;
export const RACK = { x: LEFT + STAGE.w + SPACE, w: MAIN.w - STAGE.w - PAD * 2 - SPACE + 18 };

export class Stage {
  private glass!: Phaser.GameObjects.Container;
  private side = 0;
  private turn = 0;
  private look!: Look;
  private showing: Showing = "wear";
  private pet: string | null = null;

  constructor(
    private readonly shell: WindowScene,
    private readonly closet: ClosetFile,
    private readonly worn: () => Look[],
  ) {}

  draw(box: Phaser.GameObjects.Container) {
    const { shell } = this;
    const { frame_width: w, frame_height: h } = this.closet.shape;
    const back = new Skin(shell, "stage", STAGE.w, STAGE.h).setPosition(LEFT, TOP);
    this.glass = new Phaser.GameObjects.Container(shell, LEFT + (STAGE.w - w * SCALE) / 2, TOP + STAGE.h - FLOOR - h * SCALE);
    const y = TOP + STAGE.h + 12;
    const left = new Button(shell, "", () => this.rotate(1), { icon: "back", width: 60 }).setPosition(LEFT, y);
    const right = new Button(shell, "", () => this.rotate(-1), { icon: "next", width: 60 }).setPosition(LEFT + STAGE.w - 60, y);
    const label = text(shell, "돌려 보기");
    label.setPosition(LEFT + Math.round((STAGE.w - label.width) / 2), y + 12);
    box.add([back, this.glass, left, right, label]);
  }

  async show(look: Look, showing: Showing = "wear", pet: string | null = null) {
    const turn = ++this.turn;
    const { shell, closet } = this;
    this.look = { ...look };
    this.showing = showing;
    this.pet = pet;
    const animal = showing === "pet" && pet ? petFile(closet, pet) : null;
    await Promise.all([bringSheets(shell, closet, look), animal && bringPet(shell, closet, animal)]);
    if (turn !== this.turn) return;
    const { directions, animations, frame_width: w, frame_height: h } = closet.shape;
    const frame = animations[`idle_${directions[this.side]}`].frames[0];
    const car = showing === "ride" ? rideOf(closet, look) : null;
    const paint = car && rideKey(shell, closet, look);
    this.glass.removeAll(true);
    if (showing === "gear") {
      const picture = new Phaser.GameObjects.Image(shell, (w * SCALE) / 2, (h * SCALE) / 2, "shelf", `${GEAR.views[this.side % GEAR.views.length]}/${look.laptop}`);
      this.glass.add(picture.setScale(GEAR.scale));
    } else if (car && paint) {
      this.ride(paint, car);
    } else if (animal && shell.textures.exists(animal)) {
      this.stand(animal);
    } else {
      for (const key of sheetKeys(shell, closet, this.look)) this.glass.add(new Phaser.GameObjects.Image(shell, 0, 0, key, frame).setOrigin(0).setScale(SCALE));
    }
    dropSheets(shell, closet, [...this.worn(), this.look], true);
  }

  private ride(file: string, item: VehicleItem) {
    const { shell, closet } = this;
    const { anchor, animations, directions, ride, frame_width: w, frame_height: h } = closet.shape;
    const cut = cutOf(closet, item);
    const scale = Math.min(RIDE.scale, Math.floor(STAGE.w / cut.frame_width));
    const facing = directions[this.side];
    const first = ride.directions.indexOf(facing) * (cut.rest + cut.phases) * 2;
    const x = anchor.x * SCALE;
    const y = anchor.y * SCALE - RIDE.up;
    const car = (frame: number) => new Phaser.GameObjects.Image(shell, x, y, file, frame).setOrigin(cut.anchor.x / cut.frame_width, cut.anchor.y / cut.frame_height).setScale(scale);
    const seated = animations[`${item.pose}_${facing}`].frames[0];
    const rider = sheetKeys(shell, closet, this.look).map((key) => new Phaser.GameObjects.Image(shell, x, y - item.lift * scale, key, seated).setOrigin(anchor.x / w, anchor.y / h).setScale(scale));
    this.glass.add([car(first), ...rider, car(first + 1)]);
  }

  private stand(file: string) {
    const { anchor, directions, pet } = this.closet.shape;
    const frame = pet.animations[`idle_${directions[this.side]}`].frames[0];
    const picture = new Phaser.GameObjects.Image(this.shell, anchor.x * SCALE, anchor.y * SCALE - PET.up, file, frame);
    this.glass.add(picture.setOrigin(pet.anchor.x / pet.frame_width, pet.anchor.y / pet.frame_height).setScale(PET.scale));
  }

  shut() {
    this.turn++;
    this.glass?.removeAll(true);
    dropSheets(this.shell, this.closet, this.worn());
  }

  private rotate(step: number) {
    const { length } = this.closet.shape.directions;
    this.side = (this.side + step + length) % length;
    void this.show(this.look, this.showing, this.pet);
  }
}
