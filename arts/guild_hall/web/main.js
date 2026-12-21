import { Board, FACILITIES } from './board/board.js';
import { sortByFloor } from './depth.js';
import { nameOf } from './names.js';
import { advance, asset, loadRoom, project } from './room.js';
import { listen } from './pointer.js';
import { canUse, lightUp, pickTarget } from './rules.js';
import { View } from './view.js';
import { Figure } from './wardrobe/figure.js';
import { Wardrobe } from './wardrobe/wardrobe.js';

const ENTRANCE = { x: 288, y: 480 };
const SPEED = 96;
const WALL = 112;
const SORTED = 1000;
const FRONT = 5000;
const YELLOW = 0xf0c24a;
const BLUE = 0x2f5bea;
const RELEASE = 90;
const KEYS = {
  KeyW: [0, -1], ArrowUp: [0, -1],
  KeyS: [0, 1], ArrowDown: [0, 1],
  KeyA: [-1, 0], ArrowLeft: [-1, 0],
  KeyD: [1, 0], ArrowRight: [1, 0],
};
const COMPASS = { '0,1': 'S', '-1,1': 'SW', '-1,0': 'W', '-1,-1': 'NW', '0,-1': 'N', '1,-1': 'NE', '1,0': 'E', '1,1': 'SE' };

const $ = selector => document.querySelector(selector);
const query = new URLSearchParams(location.search);
const rules = {
  hover: query.get('hover') ?? 'use',
  target: query.get('target') ?? 'nearest',
  bodies: query.get('bodies') ?? 'off',
  map: query.get('map') ?? 'guild_hall_example',
};

const PLACES = { ...FACILITIES, wardrobe: '옷장' };

const board = new Board();
let wardrobe = null;
const inWindow = () => board.isOpen || Boolean(wardrobe?.isOpen);
const isOpen = () => inWindow() || !$('#dialog').hidden;
const titleOf = thing => PLACES[thing.facility] ?? nameOf(thing.name);
const close = () => { $('#dialog').hidden = true; };

function open(title, text) {
  $('#dialog h1').textContent = title;
  $('#dialog p').textContent = text;
  $('#dialog').hidden = false;
}

class Hall extends Phaser.Scene {
  constructor(room, look) {
    super('hall');
    this.room = room;
    this.look = look;
    this.things = [];
    this.held = new Set();
    this.mouse = null;
    this.grabbing = false;
    this.dragging = false;
    this.walking = false;
    this.target = null;
    this.facing = 'N';
    this.turning = 0;
    this.at = { ...ENTRANCE, half: room.closet.characters[0].body_half };
  }

  preload() {
    for (const p of new Map(this.room.pieces.map(piece => [piece.texture, piece])).values()) {
      this.load.image(p.sheet ? p.texture + '_sheet' : p.texture, p.url);
      if (p.outline) this.load.image(p.outline, asset(`out/outlines/${p.outline}.png`));
    }
    this.figure = new Figure(this, this.room.closet, this.room.layers.findLastIndex(l => l.name.startsWith('floor')) + 0.5);
    this.figure.queue(this.look);
  }

  create() {
    this.spreadSheets();
    this.placeRoom();
    this.placePlayer();
    this.bodies = this.add.graphics().setDepth(FRONT * 2);
    this.drawBodies();

    const { cols, rows } = this.room;
    this.onPlayer = () => this.figure.entry.image;
    this.view = new View(this.cameras.main, { left: -rows * 32, right: cols * 32, top: -WALL, bottom: (cols + rows) * 16 }, this.onPlayer);

    listen(this.game.canvas, {
      hover: p => { this.mouse = p; },
      hold: () => { this.grabbing = this.view.held = true; if (!this.view.focus) this.view.release(); },
      drag: (dx, dy) => { this.dragging = this.grabbing; this.view.drag(dx, dy); },
      drop: speed => { if (this.dragging && !this.view.focus) this.view.fling(speed); this.grabbing = this.dragging = this.view.held = false; },
      pinch: (factor, now, before) => { this.dragging = true; this.view.zoomBy(factor, now, before); },
      wheel: (factor, p) => this.view.zoomBy(factor, this.walking ? null : p),
      tap: p => this.click(this.pick(p)),
    });
    addEventListener('keydown', e => this.press(e));
    addEventListener('keyup', e => this.held.delete(e.code));
    addEventListener('blur', () => this.held.clear());
  }

  spreadSheets() {
    for (const [key, { frameWidth: w, frameHeight: h }] of new Map(this.room.pieces.filter(p => p.sheet).map(p => [p.texture, p.sheet]))) {
      const sheet = this.textures.get(key + '_sheet').getSourceImage();
      const cols = sheet.width / w;
      const rows = sheet.height / h;
      const canvas = document.createElement('canvas');
      canvas.width = cols * (w + 2);
      canvas.height = rows * (h + 2);
      const pen = canvas.getContext('2d');
      for (let i = 0; i < cols * rows; i++) {
        const c = i % cols;
        const r = Math.floor(i / cols);
        pen.drawImage(sheet, c * w, r * h, w, h, c * (w + 2) + 1, r * (h + 2) + 1, w, h);
      }
      this.textures.addSpriteSheet(key, canvas, { frameWidth: w, frameHeight: h, margin: 1, spacing: 2 });
      this.textures.remove(key + '_sheet');
    }
  }

  place(thing) {
    const { piece, flip, x, y } = thing;
    const spot = project(x, y);
    const left = Math.floor(spot.x - piece.w / 2);
    const top = Math.floor(spot.y - (piece.centered ? piece.h / 2 : piece.h));
    const image = this.add.image(left, top, piece.texture, piece.frame).setOrigin(0).setFlipX(flip);
    const entry = { name: piece.name, image, box: thing.boxes[0] ?? null, near: piece.near ?? 0, facility: thing.facility, host: null, riders: [] };
    if (piece.outline) {
      entry.outline = this.add.image(left, top, piece.outline).setOrigin(0).setFlipX(flip).setVisible(false);
      this.things.push(entry);
    }
    return entry;
  }

  placeRoom() {
    const firstSorted = this.room.layers.findIndex(l => l.sorted);
    this.room.layers.forEach((layer, n) => {
      if (layer.sorted) return;
      const base = (firstSorted < 0 || n < firstSorted ? 0 : FRONT) + n;
      layer.things.forEach((thing, i) => this.lift(this.place(thing), base + i * 1e-3));
    });
    const sorted = this.room.layers.filter(l => l.sorted).flatMap(l => l.things);
    this.furniture = sorted.filter(t => t.boxes.length).map(t => this.place(t));
    const order = sortByFloor(this.furniture);
    const loose = sorted.filter(t => !t.boxes.length).sort((a, b) => a.x + a.y - b.x - b.y);
    for (const thing of loose) {
      const entry = this.place(thing);
      entry.host = this.hostOf(thing, order);
      if (entry.host) {
        entry.box = entry.host.box;
        entry.near = entry.host.near;
        entry.host.riders.push(entry);
      } else {
        entry.box = [thing.x - 1, thing.y - 1, thing.x, thing.y];
        this.furniture.push(entry);
      }
    }
  }

  lift(entry, depth) {
    if (entry.depth === depth) return;
    entry.depth = depth;
    entry.image.setDepth(depth);
    entry.outline?.setDepth(depth + 1e-4);
    entry.riders.forEach((rider, i) => this.lift(rider, depth + (i + 1) * 1e-2));
  }

  arrange() {
    const { x, y, half } = this.at;
    this.figure.entry.box = [x - half, y - half, x + half, y + half];
    sortByFloor([...this.furniture, this.figure.entry]).forEach((entry, i) => this.lift(entry, SORTED + i));
  }

  isSolid(image, x, y) {
    const u = Math.floor(x) - image.x;
    const v = Math.floor(y) - image.y;
    return u >= 0 && v >= 0 && u < image.width && v < image.height
      && this.textures.getPixelAlpha(image.flipX ? image.width - 1 - u : u, v, image.texture.key) > 0;
  }

  hostOf(thing, order) {
    const foot = project(thing.x, thing.y);
    return order.findLast(({ image }) => this.isSolid(image, foot.x, foot.y - 2)) ?? null;
  }

  pick(point) {
    const { x, y } = this.view.toWorld(point);
    let top = null;
    for (const thing of this.things) {
      if ((!top || thing.depth > top.depth) && this.isSolid(thing.image, x, y)) top = thing;
    }
    return top;
  }

  placePlayer() {
    this.figure.dress(this.look);
    this.standPlayer(false);
  }

  standPlayer(walking, ms = 0) {
    this.figure.stand(project(this.at.x, this.at.y), (walking ? 'walk_' : 'idle_') + this.facing, ms);
    this.arrange();
  }

  press(event) {
    if (inWindow()) return;
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    const use = event.code === 'KeyE' || event.code === 'Space';
    if (use || KEYS[event.code]) event.preventDefault();
    if (KEYS[event.code]) this.held.add(event.code);
    if (event.repeat) return;
    if (isOpen()) {
      if (use || event.code === 'Escape') close();
    } else if (use && this.target) {
      this.interact(this.target);
    }
  }

  click(thing) {
    if (isOpen()) close();
    else if (thing && canUse(this.at, thing, rules.hover)) this.interact(thing);
  }

  interact(thing) {
    if (thing.facility === 'wardrobe') {
      wardrobe.show();
      return;
    }
    if (thing.facility in FACILITIES) {
      board.show(thing.facility);
      return;
    }
    open(titleOf(thing), `${thing.name}와(과) 상호작용했습니다. 실제 기능은 여기에 연결합니다.`);
  }

  heading() {
    let x = 0;
    let y = 0;
    for (const code of this.held) {
      x += KEYS[code][0];
      y += KEYS[code][1];
    }
    return [Math.sign(x), Math.sign(y)];
  }

  turn(next, ms) {
    const releasing = next.length < this.facing.length && this.facing.includes(next);
    this.turning = releasing ? this.turning + ms : 0;
    if (releasing && this.turning < RELEASE) return;
    this.facing = next;
    this.turning = 0;
  }

  update(_, ms) {
    const [x, y] = isOpen() ? [0, 0] : this.heading();
    const before = this.walking;
    this.walking = false;
    if (x || y) {
      this.turn(COMPASS[[x, y]], ms);
      const size = Math.hypot(x + y, y - x);
      const reach = SPEED * Math.min(ms, 50) / 1000 / size;
      const next = advance(this.room, this.at, (x + y) * reach, (y - x) * reach);
      this.walking = Math.hypot(next.x - this.at.x, next.y - this.at.y) > 0.01;
      this.at = next;
    }
    if (!x && !y) this.turning = 0;
    this.standPlayer(this.walking, ms);
    if (this.walking && !before) this.view.lookAt(this.onPlayer);
    this.view.update(ms);
    this.light();
  }

  light() {
    const [x, y] = Object.keys(COMPASS).find(k => COMPASS[k] === this.facing).split(',').map(Number);
    const size = Math.hypot(x + y, y - x);
    const ahead = { x: (x + y) / size, y: (y - x) / size };
    const hovered = this.mouse && !this.dragging ? this.pick(this.mouse) : null;
    const lit = lightUp(this.things, this.at, hovered, rules.hover);
    for (const thing of this.things) {
      const color = lit.get(thing);
      thing.outline.setVisible(Boolean(color));
      if (color) thing.outline.setTint(color === 'yellow' ? YELLOW : BLUE);
    }
    this.lit = lit;
    this.target = pickTarget(lit, this.at, ahead, hovered, rules.target);
    const ready = !isOpen() && lit.get(hovered) === 'blue';
    this.game.canvas.style.cursor = this.dragging ? 'grabbing' : ready ? 'pointer' : 'grab';
    this.showPrompt();
  }

  showPrompt() {
    const prompt = $('#prompt');
    prompt.hidden = !this.target || isOpen();
    if (prompt.hidden) return;
    const { image } = this.target;
    const crown = this.target.crown ??= this.crownOf(image);
    const spot = this.view.toScreen({ x: image.x + image.width / 2, y: image.y + crown });
    prompt.querySelector('span').textContent = titleOf(this.target);
    const left = spot.x - prompt.offsetWidth / 2;
    const top = spot.y - prompt.offsetHeight - 6;
    const px = Phaser.Math.Clamp(Math.round(left), 8, innerWidth - prompt.offsetWidth - 8);
    const py = Phaser.Math.Clamp(Math.round(top), 8, innerHeight - prompt.offsetHeight - 8);
    prompt.style.transform = `translate(${px}px, ${py}px)`;
  }

  crownOf(image) {
    for (let y = 0; y < image.height; y++) {
      for (let x = 0; x < image.width; x++) {
        if (this.textures.getPixelAlpha(x, y, image.texture.key)) return y;
      }
    }
    return 0;
  }

  drawBodies() {
    const shape = ([x0, y0, x1, y1], gap = 0) => [[x0 - gap, y0 - gap], [x1 + gap, y0 - gap], [x1 + gap, y1 + gap], [x0 - gap, y1 + gap]]
      .map(([x, y]) => project(x, y));
    this.bodies.clear().setVisible(rules.bodies === 'on');
    this.bodies.lineStyle(1, 0x50dc82, 0.8);
    for (const t of this.things) if (t.box && !t.host) this.bodies.strokePoints(shape(t.box, t.near + this.at.half), true);
    this.bodies.fillStyle(0xd23c32, 0.45);
    for (const box of this.room.solids) this.bodies.fillPoints(shape(box), true);
  }
}

function showRules() {
  for (const group of document.querySelectorAll('[data-rule]')) {
    for (const button of group.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(rules[group.dataset.rule] === button.value));
    }
  }
}

async function start() {
  showRules();
  const room = await loadRoom(rules.map);
  wardrobe = new Wardrobe(room.closet, look => scene.figure.wear(look));
  const scene = new Hall(room, wardrobe.worn);
  const game = new Phaser.Game({
    type: Phaser.AUTO,
    parent: 'game',
    backgroundColor: '#2e2e30',
    pixelArt: true,
    banner: false,
    audio: { noAudio: true },
    input: { keyboard: false, mouse: false, touch: false },
    scale: { mode: Phaser.Scale.RESIZE, width: '100%', height: '100%' },
    scene,
  });
  globalThis.hall = { game, scene, rules };

  $('#panel').addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    button.blur();
    if (button.value === 'all') scene.view.showAll();
    if (button.value === 'me') scene.view.lookAt(scene.onPlayer);
    if (!button.closest('[data-rule]')) return;
    const rule = button.closest('[data-rule]').dataset.rule;
    rules[rule] = button.value;
    showRules();
    const next = '?' + new URLSearchParams(rules);
    if (rule === 'map') location.search = next;
    else history.replaceState(null, '', next);
    scene.drawBodies();
  });
}

$('#dialog').addEventListener('click', close);
start().catch(error => open('맵을 띄우지 못했습니다', error.message));
