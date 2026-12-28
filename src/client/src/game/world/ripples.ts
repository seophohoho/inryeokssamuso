import * as Phaser from "phaser";

export const DROP = 16;

const FRAGMENT = `
#define SHADER_NAME WATER_FS
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform sampler2D uMainSampler;
uniform sampler2D uShore;
uniform vec2 uSize;
uniform vec2 uCenter;
uniform vec2 uSpan;
uniform float uZoom;
uniform float uTime;
varying vec2 outTexCoord;

float hash(vec2 p) {
  p = fract(p * vec2(0.1031, 0.1130));
  p += dot(p, p.yx + 33.33);
  return fract((p.x + p.y) * p.x * 7.13);
}

float cloud(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

vec2 plane(vec2 w) {
  float y = w.y - ${DROP}.0;
  return vec2(y + w.x * 0.5, y - w.x * 0.5) / uSpan;
}

float depthAt(vec4 s) {
  return (s.r * 255.0 - 128.0) * 2.0;
}

float dash(vec2 w, vec2 cell, float rate, float share, float t) {
  float row = floor(w.y / cell.y);
  float slide = floor(hash(vec2(row, 7.0)) * cell.x + t * (hash(vec2(row, 3.0)) - 0.5) * 9.0);
  vec2 id = vec2(floor((w.x + slide) / cell.x), row);
  float phase = fract(t * rate * (0.6 + hash(id + 5.0) * 0.8) + hash(id + 11.0));
  float turn = floor(t * rate * (0.6 + hash(id + 5.0) * 0.8) + hash(id + 11.0));
  float on = step(hash(id + turn * 1.7), share);
  float half_ = floor(sin(phase * 3.1416) * cell.x * (0.18 + hash(id + 2.0) * 0.22));
  float x = mod(w.x + slide, cell.x) - cell.x * 0.5;
  float y = floor(mod(w.y, cell.y)) - floor(hash(id + 17.0) * cell.y);
  return on * step(abs(x), half_) * step(abs(y), 0.5);
}

void main() {
  vec2 screen = vec2(outTexCoord.x, 1.0 - outTexCoord.y) * uSize;
  vec2 w = floor(uCenter + (screen - uSize * 0.5) / uZoom) + 0.5;
  vec2 at = plane(w);
  if (at.x < 0.0 || at.y < 0.0 || at.x > 1.0 || at.y > 1.0) { gl_FragColor = vec4(0.0); return; }
  float d = depthAt(texture2D(uShore, at));
  if (d < -28.0) { gl_FragColor = vec4(0.0); return; }

  float t = floor(uTime * 8.0) / 8.0;
  float grain = (hash(floor(w / vec2(2.0, 1.0))) - 0.5) * 14.0;
  float q = d + grain + (cloud(w * vec2(0.02, 0.04)) - 0.5) * 60.0;
  vec3 color = vec3(0.427, 0.702, 0.718);
  color = mix(color, vec3(0.341, 0.631, 0.690), step(12.0, d + grain * 0.6));
  color = mix(color, vec3(0.290, 0.573, 0.651), step(58.0, q));
  color = mix(color, vec3(0.243, 0.514, 0.608), step(140.0, q));

  float sky = cloud(w * vec2(0.0065, 0.013) + vec2(t * 0.035, t * 0.012));
  float haze = sky + (hash(floor(w / 2.0) + 3.0) - 0.5) * 0.05;
  color += vec3(0.045, 0.050, 0.045) * (step(0.58, haze) + step(0.70, haze));

  float sway = floor(sin(w.y * 0.46 + t * 2.7) * 1.4 + sin(w.y * 0.19 - t * 1.6 + w.x * 0.035) * 1.5 + 0.5);
  vec2 moved = w + vec2(sway, 0.0);

  vec4 bank = texture2D(uShore, plane(moved - vec2(0.0, float(${DROP}))));
  float under = step(depthAt(bank), 0.0);
  float deck = step(0.5, bank.g);
  float course = step(0.5, fract(w.y / 5.0));
  color = mix(color, mix(vec3(0.545, 0.569, 0.596), vec3(0.478, 0.514, 0.549), course), under * (1.0 - deck) * 0.62);
  color = mix(color, vec3(0.290, 0.259, 0.243), deck * 0.55);

  vec4 echo = texture2D(uMainSampler, outTexCoord + vec2(sway * uZoom / uSize.x, 0.0));
  if (echo.a > 0.5 && under * (1.0 - deck) < 0.5) color = mix(color, echo.rgb / echo.a * vec3(0.80, 0.93, 1.0), 0.60);

  float light = dash(w, vec2(34.0, 9.0), 0.30, 0.42, t);
  float dark = dash(w + vec2(211.0, 97.0), vec2(29.0, 11.0), 0.24, 0.36, t + 40.0);
  color = mix(color, vec3(0.710, 0.875, 0.898), light * 0.50);
  color = mix(color, vec3(0.161, 0.400, 0.502), dark * 0.42);

  float edge = d - 5.0 - sin(t * 1.4 + cloud(w * 0.03) * 9.0) * 3.0;
  float foam = step(abs(edge), 2.2) * step(0.34, hash(floor((w + vec2(t * 2.0, 0.0)) / vec2(7.0, 3.0))));
  color = mix(color, vec3(0.843, 0.937, 0.937), foam * (1.0 - deck) * 0.62);

  vec2 tile = floor(w / vec2(15.0, 9.0));
  float luck = hash(tile + 41.0);
  float beat = t * 0.32 + luck * 17.0;
  float lit = step(0.80, hash(tile + floor(beat) * 3.1)) * step(0.56, cloud(w * vec2(0.010, 0.020) - vec2(t * 0.02, 0.0)));
  vec2 p = abs(floor(mod(w, vec2(15.0, 9.0))) - vec2(7.0, 4.0));
  float swell = step(0.12, fract(beat)) * step(fract(beat), 0.30);
  float star = step(p.x + p.y, 0.5) * step(fract(beat), 0.42) + swell * (step(p.y, 0.5) * step(p.x, 2.0) + step(p.x, 0.5) * step(p.y, 1.0));
  color = mix(color, vec3(0.973, 0.988, 0.957), min(1.0, star) * lit * 0.92 * step(10.0, d));

  gl_FragColor = vec4(color, 1.0);
}
`;

const { PostFXPipeline } = Phaser.Renderer.WebGL.Pipelines;

export class Ripples extends PostFXPipeline {
  static readonly KEY = "water";
  shore!: Phaser.Textures.Texture;
  span = { x: 1, y: 1 };
  x = 0;
  y = 0;
  zoom = 1;
  time = 0;

  constructor(game: Phaser.Game) {
    super({ game, name: Ripples.KEY, fragShader: FRAGMENT });
  }

  onDraw(source: Phaser.Renderer.WebGL.RenderTarget) {
    this.bind();
    this.set1i("uShore", 1);
    this.set2f("uSize", source.width, source.height);
    this.set2f("uCenter", this.x, this.y);
    this.set2f("uSpan", this.span.x, this.span.y);
    this.set1f("uZoom", this.zoom);
    this.set1f("uTime", this.time);
    this.bindTexture(this.shore.source[0].glTexture!, 1);
    this.bindAndDraw(source);
  }
}
