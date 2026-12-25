import * as Phaser from "phaser";
import { PX } from "../size";
import { Skin } from "./skin";
import { TRACK, ceil3 } from "./theme";

const BAR = 18;
const LEAST = 48;
const ROOM = 48;

export interface Area {
  x: number;
  y: number;
  w: number;
  h: number;
}

export class ScrollArea {
  readonly box: Phaser.GameObjects.Container;
  readonly camera: Phaser.Cameras.Scene2D.Camera;
  private readonly track: Phaser.GameObjects.Rectangle;
  private readonly thumb: Skin;
  private tall = 0;
  private barred = true;
  private grip: number | null = null;
  private touch: { id: number; y: number } | null = null;

  constructor(
    private readonly scene: Phaser.Scene,
    private readonly frame: Phaser.GameObjects.Container,
    private area: Area,
    track: number = TRACK,
  ) {
    this.box = scene.add.container();
    this.camera = scene.cameras.add(area.x, area.y, area.w - BAR, area.h);
    this.track = new Phaser.GameObjects.Rectangle(scene, 0, 0, BAR, area.h, track).setOrigin(0).setInteractive();
    this.thumb = new Skin(scene, "thumb", BAR, LEAST);
    this.thumb.setInteractive({ useHandCursor: true });
    frame.add([this.track, this.thumb]);
    scene.cameras.main.ignore(this.box);
    let top = frame;
    while (top.parentContainer) top = top.parentContainer;
    this.camera.ignore(top);

    this.thumb.on("pointerdown", (pointer: Phaser.Input.Pointer) => (this.grip = pointer.y - this.thumb.y));
    this.track.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      this.grip = this.thumb.displayHeight / 2;
      this.follow(pointer);
    });
    scene.input.on("pointerdown", (pointer: Phaser.Input.Pointer) => {
      if (pointer.wasTouch && this.holds(pointer)) this.touch = { id: pointer.id, y: pointer.y };
    });
    scene.input.on("pointermove", (pointer: Phaser.Input.Pointer) => this.follow(pointer));
    scene.input.on("pointerup", () => (this.grip = this.touch = null));
    scene.input.on("wheel", (pointer: Phaser.Input.Pointer, _over: unknown, _dx: number, dy: number) => {
      if (this.holds(pointer)) this.by(dy * (pointer.event as WheelEvent).deltaMode * 32 || dy);
    });
    this.box.on("reveal", (node: Phaser.GameObjects.Container) => this.reveal(node));
    this.place(area);
  }

  get at() {
    return this.camera.scrollY;
  }

  place(area: Area) {
    this.area = area;
    this.camera.setViewport(area.x, area.y, area.w - BAR, area.h);
    this.track.setPosition(area.x + area.w - BAR, area.y).setSize(BAR, area.h);
    this.track.input!.hitArea.setTo(0, 0, BAR, area.h);
    this.scrollTo(this.at);
  }

  setShown(shown: boolean, barred = shown) {
    this.camera.setVisible(shown);
    this.barred = barred;
  }

  setTall(tall: number) {
    this.tall = tall;
    this.scrollTo(this.at);
  }

  scrollTo(y: number) {
    const most = Math.max(0, this.tall - this.area.h);
    this.camera.setScroll(0, Math.round(Phaser.Math.Clamp(y, 0, most)));
    const barred = this.barred && most > 0;
    this.track.setVisible(barred);
    this.thumb.setVisible(barred);
    if (!barred) return;
    const size = ceil3(Math.max(LEAST, (this.area.h * this.area.h) / this.tall));
    this.thumb.dress("thumb", BAR, size);
    this.thumb.setPosition(this.track.x, Math.round(this.area.y + (this.at / most) * (this.area.h - size)));
  }

  by(dy: number) {
    this.scrollTo(this.at + dy);
  }

  toScreen(node: Phaser.GameObjects.Components.Transform) {
    const { tx, ty } = node.getWorldTransformMatrix();
    return { x: tx + this.area.x, y: ty - this.at + this.area.y };
  }

  private reveal(node: Phaser.GameObjects.Container) {
    const { ty } = node.getWorldTransformMatrix();
    this.scrollTo(Phaser.Math.Clamp(this.at, ty + node.displayHeight + ROOM - this.area.h, ty - ROOM));
  }

  private holds({ x, y }: Phaser.Input.Pointer) {
    const { area } = this;
    return this.camera.visible && x >= area.x && x < area.x + area.w && y >= area.y && y < area.y + area.h;
  }

  private follow(pointer: Phaser.Input.Pointer) {
    if (!pointer.isDown) return;
    if (this.grip !== null) {
      const free = this.area.h - this.thumb.displayHeight;
      const most = Math.max(0, this.tall - this.area.h);
      this.scrollTo(((pointer.y - this.grip - this.area.y) / Math.max(PX, free)) * most);
    } else if (this.touch?.id === pointer.id) {
      this.by(this.touch.y - pointer.y);
      this.touch.y = pointer.y;
    }
  }
}
