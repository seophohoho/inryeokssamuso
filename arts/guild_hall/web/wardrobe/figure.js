import { asset } from '../room.js';
import { dye } from './dye.js';
import { layers } from './outfit.js';

const SHADOW = { key: 'figure_shadow', width: 22, height: 11, color: 0x21151a, alpha: 0.4 };

function shadowTexture(scene) {
  const { key, width, height, color } = SHADOW;
  if (scene.textures.exists(key)) return key;
  const pen = scene.make.graphics({}, false).fillStyle(color);
  for (let y = 0; y < height; y++) {
    const up = (2 * y + 1) / height - 1;
    const half = Math.round(width / 2 * Math.sqrt(1 - up * up));
    pen.fillRect(width / 2 - half, y, half * 2, 1);
  }
  pen.generateTexture(key, width, height).destroy();
  return key;
}

export class Figure {
  constructor(scene, closet, floor) {
    this.scene = scene;
    this.closet = closet;
    this.shape = closet.characters[0];
    this.shadow = scene.add.image(0, 0, shadowTexture(scene)).setOrigin(0.5, Math.floor(SHADOW.height / 2) / SHADOW.height).setAlpha(SHADOW.alpha).setDepth(floor);
    this.images = [];
    this.entry = { image: null, riders: [] };
    this.turn = 0;
    this.action = null;
    this.clock = 0;
  }

  queue(look) {
    const { frame_width: frameWidth, frame_height: frameHeight } = this.shape;
    const missing = layers(this.closet, look).filter(({ file }) => !this.scene.textures.exists(file));
    for (const { file } of missing) this.scene.load.spritesheet(file, asset(file), { frameWidth, frameHeight });
    return missing.length;
  }

  async wear(look) {
    const turn = ++this.turn;
    if (this.queue(look)) {
      await new Promise(done => {
        this.scene.load.once('complete', done);
        this.scene.load.start();
      });
    }
    if (turn === this.turn) this.dress(look);
  }

  texture({ file, color }) {
    if (!color) return file;
    const { textures } = this.scene;
    const { frame_width: frameWidth, frame_height: frameHeight } = this.shape;
    const key = file + color;
    if (!textures.exists(key)) textures.addSpriteSheet(key, dye(textures.get(file).getSourceImage(), color), { frameWidth, frameHeight });
    return key;
  }

  discard() {
    const { children, textures } = this.scene;
    const worn = new Set(children.list.map(child => child.texture?.key));
    for (const key of textures.getTextureKeys()) if (key.includes('#') && !worn.has(key)) textures.remove(key);
  }

  dress(look) {
    const { anchor, frame_width: w, frame_height: h } = this.shape;
    const keys = layers(this.closet, look).filter(({ file }) => this.scene.textures.exists(file)).map(layer => this.texture(layer));
    while (this.images.length > keys.length) this.images.pop().destroy();
    keys.forEach((key, i) => {
      if (this.images[i]) this.images[i].setTexture(key, this.frame);
      else this.images.push(this.scene.add.image(0, 0, key, this.frame).setOrigin(anchor.x / w, anchor.y / h));
    });
    this.discard();
    const [body, ...clothes] = this.images;
    this.entry.image = body;
    this.entry.riders = clothes.map(image => ({ image, riders: [] }));
    this.entry.depth = null;
  }

  stand(spot, action, ms) {
    const x = Math.round(spot.x);
    const y = Math.round(spot.y);
    this.clock = action === this.action ? this.clock + ms : 0;
    this.action = action;
    const { frames, fps } = this.shape.animations[action];
    this.frame = frames[Math.floor(this.clock * fps / 1000) % frames.length];
    this.shadow.setPosition(x, y);
    for (const image of this.images) image.setPosition(x, y).setFrame(this.frame);
  }
}
