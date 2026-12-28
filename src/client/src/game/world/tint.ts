import * as Phaser from "phaser";
import type { Light } from "@shared/logic/room";

const LAMPS = 32;
const BANDS = 6;

const FRAGMENT = `
#define SHADER_NAME TINT_FS
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D uMainSampler;
uniform vec2 uSize;
uniform vec2 uCenter;
uniform float uZoom;
uniform vec3 uShade;
uniform vec3 uLight;
uniform vec3 uGlaze;
uniform float uPower;
uniform int uCount;
uniform vec4 uPools[${LAMPS}];
uniform vec3 uBulbs[${LAMPS}];
varying vec2 outTexCoord;

float bayer(vec2 p) {
  vec2 a = mod(floor(p), 2.0);
  vec2 b = mod(floor(p / 2.0), 2.0);
  float fine = mod(a.x * 2.0 + a.y * 3.0, 4.0);
  float wide = mod(b.x * 2.0 + b.y * 3.0, 4.0);
  return (fine * 4.0 + wide + 0.5) / 16.0;
}

float stepped(float v, float grain) {
  float at = v * ${BANDS}.0;
  return (floor(at) + step(grain, clamp((fract(at) - 0.3) * 2.5, 0.0, 1.0))) / ${BANDS}.0;
}

void main() {
  vec4 seen = texture2D(uMainSampler, outTexCoord);
  vec2 screen = vec2(outTexCoord.x, 1.0 - outTexCoord.y) * uSize;
  vec2 w = floor(uCenter + (screen - uSize * 0.5) / uZoom) + 0.5;
  float luma = dot(seen.rgb, vec3(0.299, 0.587, 0.114));
  vec3 mood = mix(uShade, uLight, smoothstep(0.08, 0.85, luma));
  float pool = 0.0;
  float halo = 0.0;
  if (uPower > 0.0) {
    for (int i = 0; i < ${LAMPS}; i++) {
      if (i >= uCount) break;
      vec4 lamp = uPools[i];
      vec3 bulb = uBulbs[i];
      vec2 off = w - lamp.xy;
      vec2 ground = off * lamp.zw;
      float near = max(0.0, 1.0 - dot(ground, ground));
      pool += near * near;
      vec2 air = vec2(abs(off.x) - bulb.x, off.y + bulb.y) * bulb.z;
      float close = max(0.0, 1.0 - dot(air, air));
      halo += close * close * close;
    }
    float grain = bayer(w);
    pool = stepped(min(pool, 1.0), grain) * uPower;
    halo = stepped(min(halo, 1.0), grain) * uPower;
  }
  vec3 warm = mix(mood, vec3(1.10, 0.98, 0.78), pool);
  vec3 color = seen.rgb * warm + uGlaze * (1.0 - pool) + vec3(1.0, 0.80, 0.46) * halo * 0.55;
  gl_FragColor = vec4(mix(seen.rgb, color, seen.a), 1.0);
}
`;

const { PostFXPipeline } = Phaser.Renderer.WebGL.Pipelines;

export type Rgb = [number, number, number];

export interface Lamp extends Light {
  x: number;
  y: number;
}

const modes = new WeakMap<object, number>();

export function bright({ renderer }: Phaser.Scene) {
  if (!(renderer instanceof Phaser.Renderer.WebGL.WebGLRenderer)) return Phaser.BlendModes.NORMAL;
  const { gl } = renderer;
  const mode = modes.get(renderer) ?? renderer.addBlendMode([gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE_MINUS_SRC_ALPHA], gl.FUNC_ADD);
  modes.set(renderer, mode);
  return mode;
}

export class Tint extends PostFXPipeline {
  static readonly KEY = "tint";
  center = { x: 0, y: 0 };
  zoom = 1;
  shade: Rgb = [1, 1, 1];
  light: Rgb = [1, 1, 1];
  glaze: Rgb = [0, 0, 0];
  power = 0;
  lamps: Lamp[] = [];

  constructor(game: Phaser.Game) {
    super({ game, name: Tint.KEY, fragShader: FRAGMENT });
  }

  onDraw(source: Phaser.Renderer.WebGL.RenderTarget) {
    const { x, y } = this.center;
    const near = this.lamps.length > LAMPS ? [...this.lamps].sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y)).slice(0, LAMPS) : this.lamps;
    this.bind();
    this.set2f("uSize", source.width, source.height);
    this.set2f("uCenter", x, y);
    this.set1f("uZoom", this.zoom);
    this.set3f("uShade", ...this.shade);
    this.set3f("uLight", ...this.light);
    this.set3f("uGlaze", ...this.glaze);
    this.set1f("uPower", this.power);
    this.set1i("uCount", near.length);
    if (near.length) {
      this.set4fv("uPools", near.flatMap((lamp) => [lamp.x, lamp.y, 1 / lamp.reach, 2 / lamp.reach]));
      this.set3fv("uBulbs", near.flatMap(({ spread, height, halo }) => [spread, height, 1 / halo]));
    }
    this.bindAndDraw(source);
  }
}
