<script setup lang="ts">
import { onBeforeUnmount, onMounted, useTemplateRef, watch } from "vue";

export type TimeOfDay = "sunrise" | "day" | "sunset" | "night";

const props = defineProps<{
  mode: TimeOfDay;
}>();

interface Star {
  x: number;
  y: number;
  size: number;
  alpha: number;
  speed: number;
  dir: number;
  color: string;
}

interface Cloud {
  x: number;
  y: number;
  w: number;
  h: number;
  speed: number;
}

interface Tower {
  x: number;
  w: number;
  h: number;
  layer: "far" | "mid";
  roof: "flat" | "step" | "antenna";
  windows: Array<{ dx: number; dy: number; lit: boolean; warm: boolean }>;
}

interface Car {
  x: number;
  lane: 0 | 1;
  dir: 1 | -1;
  speed: number;
  kind: "sedan" | "van";
  colors: Record<TimeOfDay, { body: string; top: string }>;
}

interface ShootingStar {
  x: number;
  y: number;
  vx: number;
  vy: number;
  life: number;
  maxLife: number;
}

interface Ufo {
  x: number;
  y: number;
  baseY: number;
  targetX: number;
  dir: 1 | -1;
  vx: number;
  phase: "enter" | "hover" | "zip";
  timer: number;
  tick: number;
}

interface SkyTheme {
  skyStops: Array<[number, string]>;
  horizonHaze: string;
  sunGlowInner: string;
  sunGlowMid: string;
  cloudMain: string;
  cloudShade: string;
  farWall: string;
  farEdge: string;
  farAntenna: string;
  farWinLit: string;
  farWinCool: string;
  farWinAlpha: number;
  midBody: string;
  midEdge: string;
  midShadow: string;
  midWinOff: string;
  midWinWarm: string;
  midWinCool: string;
  hqWall: string;
  hqLight: string;
  hqShade: string;
  hqOutline: string;
  hqTrim: string;
  hqTrimDark: string;
  hqRoof: string;
  hqWinDay: boolean;
  hqWinGlass: string;
  hqWinGloss: string;
  hqDoor: string;
  hqSignBg: string;
  signGlow: string | null;
  lampGlow: string | null;
  lampHead: string;
  sidewalkTop: string;
  sidewalkEdge: string;
  road: string;
  lane: string;
  bushDark: string;
  bushLight: string;
  carOutline: string;
  carGlass: string;
  headlightGlow: boolean;
  headlightAlpha: number;
  starsAlpha: number;
  antennaBlink: boolean;
}

const THEMES: Record<TimeOfDay, SkyTheme> = {
  sunrise: {
    skyStops: [
      [0, "#2f4d80"],
      [0.24, "#5777a8"],
      [0.46, "#9e8ea6"],
      [0.64, "#dfa692"],
      [0.8, "#f7c999"],
      [1, "#ffebc2"],
    ],
    horizonHaze: "rgba(255, 232, 188, 0.34)",
    sunGlowInner: "rgba(255, 238, 186, 0.55)",
    sunGlowMid: "rgba(255, 204, 138, 0.22)",
    cloudMain: "#fff2e2",
    cloudShade: "#d99aa6",
    farWall: "#7c7fa8",
    farEdge: "#9c98bc",
    farAntenna: "#676c94",
    farWinLit: "#ffe3ad",
    farWinCool: "#ffd0b8",
    farWinAlpha: 0.65,
    midBody: "#5d6488",
    midEdge: "#827fa3",
    midShadow: "#434a6b",
    midWinOff: "#4a5273",
    midWinWarm: "#ffe0a3",
    midWinCool: "#ffd6c2",
    hqWall: "#f7e4cd",
    hqLight: "#fff3e3",
    hqShade: "#d6b99c",
    hqOutline: "#332a3d",
    hqTrim: "#d9643a",
    hqTrimDark: "#b34b27",
    hqRoof: "#4a4361",
    hqWinDay: true,
    hqWinGlass: "#ffdca8",
    hqWinGloss: "#fff5e0",
    hqDoor: "#ffe8bd",
    hqSignBg: "#fffaf2",
    signGlow: "rgba(255, 212, 138, 0.22)",
    lampGlow: null,
    lampHead: "#ffe7a8",
    sidewalkTop: "#d4b5a0",
    sidewalkEdge: "#9c7e74",
    road: "#44465c",
    lane: "#f7dcc4",
    bushDark: "#38785c",
    bushLight: "#5ca679",
    carOutline: "#262233",
    carGlass: "#ffe5bd",
    headlightGlow: true,
    headlightAlpha: 0.12,
    starsAlpha: 0.35,
    antennaBlink: false,
  },
  day: {
    skyStops: [
      [0, "#68b6ff"],
      [0.32, "#92ceff"],
      [0.66, "#c6e6ff"],
      [1, "#ebf7ff"],
    ],
    horizonHaze: "rgba(236, 248, 255, 0.35)",
    sunGlowInner: "rgba(255, 248, 204, 0.5)",
    sunGlowMid: "rgba(255, 240, 178, 0.16)",
    cloudMain: "#ffffff",
    cloudShade: "#d4e9ff",
    farWall: "#96bee6",
    farEdge: "#a8ccf0",
    farAntenna: "#7da8d6",
    farWinLit: "#c9e4ff",
    farWinCool: "#c9e4ff",
    farWinAlpha: 0.55,
    midBody: "#6b8fb8",
    midEdge: "#82a6cf",
    midShadow: "#53759e",
    midWinOff: "#4b6b94",
    midWinWarm: "#dff2ff",
    midWinCool: "#dff2ff",
    hqWall: "#f3ead8",
    hqLight: "#fbf6ec",
    hqShade: "#d8cab0",
    hqOutline: "#2c3e5a",
    hqTrim: "#2563eb",
    hqTrimDark: "#1d4ed8",
    hqRoof: "#3b5278",
    hqWinDay: true,
    hqWinGlass: "#b8e0ff",
    hqWinGloss: "#e6f5ff",
    hqDoor: "#c7e7ff",
    hqSignBg: "#ffffff",
    signGlow: null,
    lampGlow: null,
    lampHead: "#fef3c7",
    sidewalkTop: "#a8c7e3",
    sidewalkEdge: "#7d9ec0",
    road: "#4c627d",
    lane: "#dbeafe",
    bushDark: "#3c8c5c",
    bushLight: "#56b376",
    carOutline: "#1e2e45",
    carGlass: "#c7e7ff",
    headlightGlow: false,
    headlightAlpha: 0,
    starsAlpha: 0,
    antennaBlink: false,
  },
  sunset: {
    skyStops: [
      [0, "#141f3d"],
      [0.24, "#31355c"],
      [0.46, "#6f445c"],
      [0.65, "#b85c4e"],
      [0.82, "#e8894a"],
      [1, "#ffcb75"],
    ],
    horizonHaze: "rgba(255, 174, 96, 0.28)",
    sunGlowInner: "rgba(255, 214, 128, 0.52)",
    sunGlowMid: "rgba(242, 120, 64, 0.22)",
    cloudMain: "#ffd694",
    cloudShade: "#6e2e45",
    farWall: "#352947",
    farEdge: "#4e395c",
    farAntenna: "#4a334f",
    farWinLit: "#ffd166",
    farWinCool: "#ff9e66",
    farWinAlpha: 0.78,
    midBody: "#2a233d",
    midEdge: "#473554",
    midShadow: "#1b1629",
    midWinOff: "#1c172b",
    midWinWarm: "#ffd166",
    midWinCool: "#ff9f54",
    hqWall: "#544057",
    hqLight: "#78586f",
    hqShade: "#37283d",
    hqOutline: "#16101f",
    hqTrim: "#e86e42",
    hqTrimDark: "#b5492b",
    hqRoof: "#2a1e33",
    hqWinDay: false,
    hqWinGlass: "#ffd166",
    hqWinGloss: "#fff1ba",
    hqDoor: "#ffdf85",
    hqSignBg: "#251c33",
    signGlow: "rgba(255, 178, 92, 0.28)",
    lampGlow: "rgba(255, 196, 102, 0.24)",
    lampHead: "#ffd166",
    sidewalkTop: "#4d384f",
    sidewalkEdge: "#302136",
    road: "#1d1a2c",
    lane: "#a67578",
    bushDark: "#244740",
    bushLight: "#3b6b5c",
    carOutline: "#120e1c",
    carGlass: "#f59e6c",
    headlightGlow: true,
    headlightAlpha: 0.2,
    starsAlpha: 0.42,
    antennaBlink: true,
  },
  night: {
    skyStops: [
      [0, "#060a16"],
      [0.34, "#0c1428"],
      [0.68, "#14213d"],
      [1, "#1e3054"],
    ],
    horizonHaze: "rgba(56, 92, 158, 0.16)",
    sunGlowInner: "rgba(254, 240, 138, 0.24)",
    sunGlowMid: "rgba(186, 214, 255, 0.08)",
    cloudMain: "rgba(38, 53, 88, 0.56)",
    cloudShade: "rgba(24, 34, 60, 0.62)",
    farWall: "#111b33",
    farEdge: "#172442",
    farAntenna: "#1f3054",
    farWinLit: "#ffd166",
    farWinCool: "#6496e8",
    farWinAlpha: 0.72,
    midBody: "#18243f",
    midEdge: "#243559",
    midShadow: "#10182b",
    midWinOff: "#0f172a",
    midWinWarm: "#ffd166",
    midWinCool: "#7cc0ff",
    hqWall: "#22304d",
    hqLight: "#31446b",
    hqShade: "#152036",
    hqOutline: "#090e1c",
    hqTrim: "#3b82f6",
    hqTrimDark: "#1d4ed8",
    hqRoof: "#131c33",
    hqWinDay: false,
    hqWinGlass: "#ffd166",
    hqWinGloss: "#fff3b0",
    hqDoor: "#ffdf85",
    hqSignBg: "#152548",
    signGlow: "rgba(96, 165, 250, 0.24)",
    lampGlow: "rgba(255, 209, 102, 0.2)",
    lampHead: "#ffd166",
    sidewalkTop: "#1e2c4d",
    sidewalkEdge: "#131d36",
    road: "#0b1120",
    lane: "#30436b",
    bushDark: "#163b36",
    bushLight: "#225c52",
    carOutline: "#050811",
    carGlass: "#5e85c4",
    headlightGlow: true,
    headlightAlpha: 0.22,
    starsAlpha: 1,
    antennaBlink: true,
  },
};

const canvasRef = useTemplateRef<HTMLCanvasElement>("canvas");

const P = 4;
let rafId = 0;
let resizeObserver: ResizeObserver | null = null;
let drawOnce: (() => void) | null = null;

watch(
  () => props.mode,
  () => {
    drawOnce?.();
  },
);

onMounted(() => {
  const canvas = canvasRef.value;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let width = 0;
  let height = 0;
  let dpr = 1;
  let stars: Star[] = [];
  let clouds: Cloud[] = [];
  let towers: Tower[] = [];
  let cars: Car[] = [];
  let shootingStars: ShootingStar[] = [];
  let nextMeteorFrames = 140;
  let ufo: Ufo | null = null;
  let ufoCooldownFrames = 900;

  const signImg = new Image();
  let signReady = false;
  signImg.onload = () => {
    signReady = true;
    drawOnce?.();
  };
  signImg.src = "/landing/title_logo.png";

  function snap(value: number) {
    return Math.floor(value / P) * P;
  }

  function seeded(n: number) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
    return x - Math.floor(x);
  }

  function buildScene() {
    if (!canvas || !ctx) return;
    width = canvas.offsetWidth || window.innerWidth;
    height = canvas.offsetHeight || window.innerHeight;
    dpr = Math.max(1, window.devicePixelRatio || 1);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingEnabled = false;

    const starCount = Math.max(28, Math.min(84, Math.floor((width * height) / 16000)));
    stars = [];
    for (let i = 0; i < starCount; i++) {
      const r1 = seeded(i * 3 + 1);
      const r2 = seeded(i * 3 + 2);
      const r3 = seeded(i * 3 + 3);
      const color = r3 > 0.86 ? "#ffd166" : r3 > 0.64 ? "#8ec5ff" : "#eef4ff";
      stars.push({
        x: snap(r1 * width),
        y: snap(r2 * height * 0.62),
        size: r3 > 0.84 ? P * 2 : P,
        alpha: 0.25 + r1 * 0.6,
        speed: 0.004 + r2 * 0.009,
        dir: i % 2 === 0 ? 1 : -1,
        color,
      });
    }

    clouds = [
      { x: width * 0.04, y: snap(height * 0.26), w: 120, h: 24, speed: 0.12 },
      { x: width * 0.72, y: snap(height * 0.12), w: 148, h: 28, speed: 0.09 },
      { x: width * 0.34, y: snap(height * 0.08), w: 96, h: 20, speed: 0.11 },
      { x: width * 0.88, y: snap(height * 0.25), w: 108, h: 20, speed: 0.08 },
    ];

    towers = [];
    const farCount = Math.ceil(width / 64) + 2;
    for (let i = 0; i < farCount; i++) {
      const r = seeded(100 + i);
      const w = snap(52 + r * 44);
      const h = snap(110 + seeded(200 + i) * 145);
      const x = snap(i * 62 - 12);
      const windows: Tower["windows"] = [];
      for (let dy = 16; dy < h - 24; dy += 16) {
        for (let dx = 8; dx < w - 12; dx += 12) {
          const wr = seeded(i * 41 + dx * 7 + dy);
          if (wr > 0.52) {
            windows.push({ dx: snap(dx), dy: snap(dy), lit: wr > 0.62, warm: wr > 0.74 });
          }
        }
      }
      towers.push({
        x,
        w,
        h,
        layer: "far",
        roof: i % 3 === 0 ? "antenna" : i % 2 === 0 ? "step" : "flat",
        windows,
      });
    }

    const leftSpecs = [
      { ratio: 0.0, w: 88, h: 232, roof: "step" as const },
      { ratio: 0.065, w: 96, h: 176, roof: "flat" as const },
      { ratio: 0.135, w: 84, h: 268, roof: "antenna" as const },
      { ratio: 0.2, w: 80, h: 156, roof: "flat" as const },
      { ratio: 0.68, w: 76, h: 148, roof: "step" as const },
      { ratio: 0.93, w: 96, h: 184, roof: "flat" as const },
    ];
    leftSpecs.forEach((spec, idx) => {
      const x = snap(width * spec.ratio);
      const windows: Tower["windows"] = [];
      for (let dy = 20; dy < spec.h - 28; dy += 20) {
        for (let dx = 12; dx < spec.w - 16; dx += 16) {
          const wr = seeded(500 + idx * 97 + dx * 13 + dy);
          windows.push({
            dx: snap(dx),
            dy: snap(dy),
            lit: wr > 0.36,
            warm: wr > 0.55,
          });
        }
      }
      towers.push({
        x,
        w: snap(spec.w),
        h: snap(spec.h),
        layer: "mid",
        roof: spec.roof,
        windows,
      });
    });

    const carColors: Array<Car["colors"]> = [
      {
        sunrise: { body: "#de625b", top: "#ff8f7d" },
        day: { body: "#e65c5c", top: "#ff8585" },
        sunset: { body: "#bd424a", top: "#e36868" },
        night: { body: "#9e333b", top: "#bf4750" },
      },
      {
        sunrise: { body: "#eba944", top: "#ffd278" },
        day: { body: "#f2b84b", top: "#ffd678" },
        sunset: { body: "#cc8435", top: "#f0ab54" },
        night: { body: "#b5822b", top: "#d49b3d" },
      },
      {
        sunrise: { body: "#4574d6", top: "#7ba3f5" },
        day: { body: "#3b82f6", top: "#70a8ff" },
        sunset: { body: "#3b5ea8", top: "#6688cf" },
        night: { body: "#2857b8", top: "#3d74e0" },
      },
      {
        sunrise: { body: "#f5e8dc", top: "#fff7f0" },
        day: { body: "#eef4fc", top: "#ffffff" },
        sunset: { body: "#b896a3", top: "#debcc4" },
        night: { body: "#6b7d9e", top: "#8fa3c4" },
      },
      {
        sunrise: { body: "#3ea38e", top: "#70c9b5" },
        day: { body: "#38b29a", top: "#66d4be" },
        sunset: { body: "#2e7870", top: "#4ea195" },
        night: { body: "#247366", top: "#349483" },
      },
    ];
    cars = [
      { x: width * 0.14, lane: 0, dir: 1, speed: 0.95, kind: "sedan", colors: carColors[0] },
      { x: width * 0.56, lane: 0, dir: 1, speed: 0.95, kind: "van", colors: carColors[3] },
      { x: width * 0.88, lane: 0, dir: 1, speed: 0.95, kind: "sedan", colors: carColors[1] },
      { x: width * 0.28, lane: 1, dir: -1, speed: 1.2, kind: "sedan", colors: carColors[2] },
      { x: width * 0.74, lane: 1, dir: -1, speed: 1.2, kind: "van", colors: carColors[4] },
    ];
  }

  function drawSky(theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    const grad = ctx.createLinearGradient(0, 0, 0, groundY);
    for (const [stop, color] of theme.skyStops) {
      grad.addColorStop(stop, color);
    }
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, width, height);
  }

  function drawHorizonMist(theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    const mistTop = groundY - 190;
    const grad = ctx.createLinearGradient(0, mistTop, 0, groundY);
    grad.addColorStop(0, "rgba(0, 0, 0, 0)");
    grad.addColorStop(1, theme.horizonHaze);
    ctx.fillStyle = grad;
    ctx.fillRect(0, mistTop, width, 190);
  }

  function drawRadialBloom(cx: number, cy: number, radius: number, theme: SkyTheme) {
    if (!ctx) return;
    const glow = ctx.createRadialGradient(cx, cy, 4, cx, cy, radius);
    glow.addColorStop(0, theme.sunGlowInner);
    glow.addColorStop(0.42, theme.sunGlowMid);
    glow.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = glow;
    ctx.fillRect(cx - radius, cy - radius, radius * 2, radius * 2);
  }

  function drawCelestial(mode: TimeOfDay, theme: SkyTheme) {
    if (!ctx) return;
    if (mode === "day") {
      const cx = snap(width * 0.12);
      const cy = snap(height * 0.12);
      drawRadialBloom(cx + 12, cy + 12, 92, theme);
      ctx.fillStyle = "#ffe58a";
      ctx.fillRect(cx, cy, 24, 24);
      ctx.fillStyle = "#fff8d6";
      ctx.fillRect(cx + P, cy + P, 16, 16);
      return;
    }

    if (mode === "sunrise") {
      const cx = snap(width * 0.22);
      const cy = snap(height * 0.4);
      drawRadialBloom(cx + 20, cy + 20, 170, theme);
      ctx.fillStyle = "#ffd384";
      ctx.fillRect(cx - 4, cy + 4, 48, 32);
      ctx.fillRect(cx + 4, cy - 4, 32, 48);
      ctx.fillStyle = "#fff2c6";
      ctx.fillRect(cx + 4, cy + 4, 32, 32);
      return;
    }

    if (mode === "sunset") {
      const cx = snap(width * 0.22);
      const cy = snap(height * 0.41);
      drawRadialBloom(cx + 24, cy + 24, 190, theme);
      ctx.fillStyle = "#ff904d";
      ctx.fillRect(cx - 4, cy + 4, 56, 36);
      ctx.fillRect(cx + 4, cy - 4, 40, 52);
      ctx.fillStyle = "#ffd166";
      ctx.fillRect(cx + 4, cy + 4, 40, 28);
      ctx.fillStyle = "#fff3c2";
      ctx.fillRect(cx + 12, cy + 8, 24, 12);
      return;
    }

    const cx = snap(width * 0.12);
    const cy = snap(height * 0.11);
    drawRadialBloom(cx + 10, cy + 12, 72, theme);
    ctx.fillStyle = "#fef08a";
    ctx.fillRect(cx + P, cy, 16, P);
    ctx.fillRect(cx, cy + P, 12, 16);
    ctx.fillRect(cx + P, cy + 20, 16, P);
    ctx.fillRect(cx + 12, cy + P, P, P);
    ctx.fillRect(cx + 12, cy + 16, P, P);
    ctx.fillStyle = "#fffbeb";
    ctx.fillRect(cx + P, cy + P, P, 12);
  }

  function drawCloud(cloud: Cloud, theme: SkyTheme) {
    if (!ctx) return;
    const px = snap(cloud.x);
    const py = snap(cloud.y);

    ctx.fillStyle = theme.cloudShade;
    ctx.fillRect(px, py + cloud.h - P * 2, cloud.w, P * 2);

    ctx.fillStyle = theme.cloudMain;
    ctx.fillRect(px, py, cloud.w, cloud.h - P);
    ctx.fillRect(px + P * 3, py - P * 2, cloud.w - P * 6, P * 2);
    ctx.fillRect(px + P * 7, py - P * 4, Math.max(P * 4, cloud.w - P * 16), P * 2);
  }

  function drawTowers(mode: TimeOfDay, theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    const showAllWindows = mode === "day" || mode === "sunrise";
    for (const layer of ["far", "mid"] as const) {
      for (const t of towers) {
        if (t.layer !== layer) continue;
        const topY = groundY - t.h;
        if (layer === "far") {
          ctx.fillStyle = theme.farWall;
          ctx.fillRect(t.x, topY, t.w, t.h);
          ctx.fillStyle = theme.farEdge;
          ctx.fillRect(t.x, topY, P, t.h);
          if (t.roof === "step") {
            ctx.fillStyle = theme.farWall;
            ctx.fillRect(t.x + P * 2, topY - P * 3, t.w - P * 4, P * 3);
          } else if (t.roof === "antenna") {
            ctx.fillStyle = theme.farAntenna;
            ctx.fillRect(t.x + snap(t.w / 2), topY - P * 6, P, P * 6);
            if (theme.antennaBlink) {
              ctx.fillStyle = "#ff6b6b";
              ctx.fillRect(t.x + snap(t.w / 2), topY - P * 7, P, P);
            }
          }
          for (const win of t.windows) {
            if (!showAllWindows && !win.lit) continue;
            ctx.fillStyle = win.warm ? theme.farWinLit : theme.farWinCool;
            ctx.globalAlpha = theme.farWinAlpha;
            ctx.fillRect(t.x + win.dx, topY + win.dy, P, P * 2);
          }
          ctx.globalAlpha = 1;
        } else {
          ctx.fillStyle = theme.midBody;
          ctx.fillRect(t.x, topY, t.w, t.h);
          ctx.fillStyle = theme.midEdge;
          ctx.fillRect(t.x, topY, P * 2, t.h);
          ctx.fillRect(t.x, topY, t.w, P);
          ctx.fillStyle = theme.midShadow;
          ctx.fillRect(t.x + t.w - P * 2, topY, P * 2, t.h);

          if (t.roof === "step") {
            ctx.fillStyle = theme.midBody;
            ctx.fillRect(t.x + P * 3, topY - P * 4, t.w - P * 6, P * 4);
            ctx.fillStyle = theme.midEdge;
            ctx.fillRect(t.x + P * 3, topY - P * 4, t.w - P * 6, P);
          } else if (t.roof === "antenna") {
            const ax = t.x + snap(t.w / 2);
            ctx.fillStyle = theme.midShadow;
            ctx.fillRect(ax - P * 2, topY - P * 3, P * 5, P * 3);
            ctx.fillRect(ax, topY - P * 10, P, P * 7);
            if (theme.antennaBlink) {
              ctx.fillStyle = "#ff6b6b";
              ctx.fillRect(ax, topY - P * 11, P, P);
            }
          }

          for (const win of t.windows) {
            if (showAllWindows) {
              ctx.fillStyle = win.lit ? (win.warm ? theme.midWinWarm : theme.midWinCool) : theme.midWinOff;
              ctx.fillRect(t.x + win.dx, topY + win.dy, P * 2, P * 3);
              ctx.fillStyle = "#ffffff";
              ctx.globalAlpha = 0.38;
              ctx.fillRect(t.x + win.dx, topY + win.dy, P, P);
              ctx.globalAlpha = 1;
            } else {
              ctx.fillStyle = win.lit ? (win.warm ? theme.midWinWarm : theme.midWinCool) : theme.midWinOff;
              ctx.fillRect(t.x + win.dx, topY + win.dy, P * 2, P * 3);
            }
          }
        }
      }
    }
  }

  function drawHqBuilding(theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    const compact = width < 1020;
    const bW = 204;
    const bH = compact ? 196 : 264;
    const preferredX = compact ? snap(width - bW - 12) : snap(Math.min(width - bW - 28, width * 0.77));
    const bx = Math.max(snap(width - bW - 8), preferredX);
    const by = groundY - bH;

    ctx.fillStyle = theme.hqOutline;
    ctx.fillRect(bx - P, by - P, bW + P * 2, bH + P);

    ctx.fillStyle = theme.hqWall;
    ctx.fillRect(bx, by, bW, bH);
    ctx.fillStyle = theme.hqLight;
    ctx.fillRect(bx, by, P * 3, bH);
    ctx.fillStyle = theme.hqShade;
    ctx.fillRect(bx + bW - P * 4, by, P * 4, bH);

    ctx.fillStyle = theme.hqRoof;
    ctx.fillRect(bx - P * 2, by - P * 3, bW + P * 4, P * 4);
    ctx.fillStyle = theme.hqTrim;
    ctx.fillRect(bx, by + P, bW, P * 2);

    const floorStart = by + 24;
    const floorEnd = groundY - 68;
    for (let wy = floorStart; wy < floorEnd; wy += 36) {
      ctx.fillStyle = theme.hqShade;
      ctx.fillRect(bx + P * 3, wy + 24, bW - P * 7, P);
      for (let col = 0; col < 4; col++) {
        const wx = bx + 20 + col * 44;
        ctx.fillStyle = theme.hqOutline;
        ctx.fillRect(wx - P, wy - P, 28 + P * 2, 20 + P * 2);
        if (theme.hqWinDay) {
          ctx.fillStyle = theme.hqWinGlass;
          ctx.fillRect(wx, wy, 28, 20);
          ctx.fillStyle = theme.hqWinGloss;
          ctx.fillRect(wx, wy, 12, 12);
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(wx + P, wy + P, P, P * 2);
        } else {
          const lit = (col + Math.floor(wy / 36)) % 5 !== 0;
          ctx.fillStyle = lit ? theme.hqWinGlass : theme.midWinOff;
          ctx.fillRect(wx, wy, 28, 20);
          if (lit) {
            ctx.fillStyle = theme.hqWinGloss;
            ctx.fillRect(wx + P, wy + P, 16, 8);
          }
        }
        ctx.fillStyle = theme.hqOutline;
        ctx.fillRect(wx + 12, wy, P, 20);
      }
    }

    const doorW = 68;
    const doorH = 48;
    const doorX = bx + snap((bW - doorW) / 2);
    const doorY = groundY - doorH;

    ctx.fillStyle = theme.hqTrim;
    ctx.fillRect(doorX - 12, doorY - 12, doorW + 24, 12);
    ctx.fillStyle = theme.hqTrimDark;
    for (let sx = doorX - 12; sx < doorX + doorW + 12; sx += 16) {
      ctx.fillRect(sx, doorY - 12, 8, 12);
    }
    ctx.fillStyle = theme.hqOutline;
    ctx.fillRect(doorX - P, doorY, doorW + P * 2, doorH);
    ctx.fillStyle = theme.hqDoor;
    ctx.fillRect(doorX, doorY + P, doorW, doorH - P);
    if (!theme.hqWinDay) {
      ctx.fillStyle = "#fff7d1";
      ctx.fillRect(doorX + P * 2, doorY + P * 2, doorW - P * 4, doorH - P * 4);
      ctx.fillStyle = "rgba(255, 215, 110, 0.22)";
      ctx.fillRect(doorX - 16, groundY, doorW + 32, 16);
    }
    ctx.fillStyle = theme.hqOutline;
    ctx.fillRect(doorX + snap(doorW / 2), doorY, P, doorH);

    const signBoardW = 178;
    const signBoardH = 47;
    const signX = bx + snap((bW - signBoardW) / 2);
    const signY = by - P * 3 - signBoardH - 12;

    ctx.fillStyle = theme.hqOutline;
    ctx.fillRect(signX + 20, signY + signBoardH, P * 2, 16);
    ctx.fillRect(signX + signBoardW - 28, signY + signBoardH, P * 2, 16);

    if (theme.signGlow) {
      ctx.fillStyle = theme.signGlow;
      ctx.fillRect(signX - 12, signY - 12, signBoardW + 24, signBoardH + 24);
      ctx.fillStyle = "rgba(255, 240, 214, 0.14)";
      ctx.fillRect(signX - 6, signY - 6, signBoardW + 12, signBoardH + 12);
    }

    ctx.fillStyle = theme.hqOutline;
    ctx.fillRect(signX - P, signY - P, signBoardW + P * 2, signBoardH + P * 2);
    ctx.fillStyle = theme.hqSignBg;
    ctx.fillRect(signX, signY, signBoardW, signBoardH);
    ctx.fillStyle = theme.hqTrim;
    ctx.fillRect(signX, signY, signBoardW, P);
    ctx.fillRect(signX, signY + signBoardH - P, signBoardW, P);

    if (signReady) {
      const logoX = signX + Math.floor((signBoardW - 162) / 2);
      const logoY = signY + Math.floor((signBoardH - 35) / 2);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(signImg, logoX, logoY, 162, 35);
    }

    const lampPositions = [bx - 24, bx + bW + 16];
    for (const lx of lampPositions) {
      if (lx < 8 || lx > width - 12) continue;
      ctx.fillStyle = theme.hqOutline;
      ctx.fillRect(lx, groundY - 44, P, 44);
      ctx.fillRect(lx - P, groundY - 48, P * 3, P * 2);
      ctx.fillStyle = theme.lampHead;
      ctx.fillRect(lx - P, groundY - 52, P * 3, P * 2);
      if (theme.lampGlow) {
        ctx.fillStyle = theme.lampGlow;
        ctx.fillRect(lx - 14, groundY - 62, 32, 28);
      }
    }
  }

  function drawGround(theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    ctx.fillStyle = theme.sidewalkTop;
    ctx.fillRect(0, groundY, width, P * 2);
    ctx.fillStyle = theme.sidewalkEdge;
    ctx.fillRect(0, groundY + P * 2, width, P);

    const roadY = groundY + P * 3;
    ctx.fillStyle = theme.road;
    ctx.fillRect(0, roadY, width, height - roadY);

    const laneLineY = roadY + 24;
    ctx.fillStyle = theme.lane;
    for (let x = 0; x < width; x += 48) {
      ctx.fillRect(x, laneLineY, 24, P);
    }

    const bushSpots = [0.05, 0.23, 0.65];
    for (const ratio of bushSpots) {
      const bx = snap(width * ratio);
      ctx.fillStyle = theme.bushDark;
      ctx.fillRect(bx, groundY - 12, 32, 12);
      ctx.fillRect(bx + P, groundY - 16, 24, P);
      ctx.fillStyle = theme.bushLight;
      ctx.fillRect(bx + P, groundY - 12, 16, P);
    }
  }

  function drawCar(car: Car, mode: TimeOfDay, theme: SkyTheme, groundY: number) {
    if (!ctx) return;
    const roadY = groundY + P * 3;
    const w = car.kind === "van" ? 56 : 48;
    const h = car.kind === "van" ? 20 : 16;
    const px = snap(car.x);
    const py = car.lane === 0 ? roadY + 20 - h : roadY + 46 - h;
    const { body, top } = car.colors[mode];

    if (theme.headlightGlow) {
      const ha = theme.headlightAlpha;
      if (car.dir === 1) {
        ctx.fillStyle = `rgba(255, 240, 170, ${ha})`;
        ctx.fillRect(px + w, py + h - 12, 32, 8);
        ctx.fillStyle = `rgba(255, 240, 170, ${ha * 0.5})`;
        ctx.fillRect(px + w + 28, py + h - 16, 28, 16);
        ctx.fillStyle = `rgba(255, 92, 92, ${ha})`;
        ctx.fillRect(px - 12, py + h - 10, 12, 6);
      } else {
        ctx.fillStyle = `rgba(255, 240, 170, ${ha})`;
        ctx.fillRect(px - 32, py + h - 12, 32, 8);
        ctx.fillStyle = `rgba(255, 240, 170, ${ha * 0.5})`;
        ctx.fillRect(px - 56, py + h - 16, 28, 16);
        ctx.fillStyle = `rgba(255, 92, 92, ${ha})`;
        ctx.fillRect(px + w, py + h - 10, 12, 6);
      }
    }

    ctx.fillStyle = theme.carOutline;
    ctx.fillRect(px - P, py + 4, w + P * 2, h - 4);
    if (car.kind === "van") {
      ctx.fillRect(px + P, py - P, w - P * 2, 12);
    } else {
      ctx.fillRect(px + 8, py - P, w - 16, 10);
    }

    ctx.fillStyle = body;
    ctx.fillRect(px, py + 8, w, h - 8);
    ctx.fillStyle = top;
    if (car.kind === "van") {
      ctx.fillRect(px + P, py, w - P * 2, 8);
    } else {
      ctx.fillRect(px + 12, py, w - 24, 8);
    }

    ctx.fillStyle = theme.carGlass;
    if (car.kind === "van") {
      if (car.dir === 1) {
        ctx.fillRect(px + w - 16, py + P, 10, 6);
        ctx.fillRect(px + 10, py + P, 18, 6);
      } else {
        ctx.fillRect(px + 6, py + P, 10, 6);
        ctx.fillRect(px + 24, py + P, 18, 6);
      }
    } else {
      ctx.fillRect(px + 14, py + P, w - 28, 6);
    }

    const headX = car.dir === 1 ? px + w - P : px;
    const tailX = car.dir === 1 ? px : px + w - P;
    ctx.fillStyle = "#fffbeb";
    ctx.fillRect(headX, py + h - 8, P, P);
    ctx.fillStyle = theme.headlightGlow ? "#ff5c5c" : "#dc2626";
    ctx.fillRect(tailX, py + h - 8, P, P);

    ctx.fillStyle = theme.carOutline;
    ctx.fillRect(px + 6, py + h - 2, 10, 8);
    ctx.fillRect(px + w - 16, py + h - 2, 10, 8);
    ctx.fillStyle = mode === "day" || mode === "sunrise" ? "#cbd5e1" : "#475569";
    ctx.fillRect(px + 9, py + h, P, P);
    ctx.fillRect(px + w - 13, py + h, P, P);
  }

  function spawnShootingStar() {
    const goRight = Math.random() > 0.35;
    const startX = goRight ? width * (0.04 + Math.random() * 0.5) : width * (0.46 + Math.random() * 0.5);
    const startY = height * (0.04 + Math.random() * 0.22);
    const speed = 4.2 + Math.random() * 2.0;
    shootingStars.push({
      x: startX,
      y: startY,
      vx: goRight ? speed : -speed,
      vy: 1.8 + Math.random() * 1.1,
      life: 0,
      maxLife: 56 + Math.floor(Math.random() * 32),
    });
  }

  function drawShootingStars(animate: boolean) {
    if (!ctx) return;
    if (animate) {
      nextMeteorFrames -= 1;
      if (nextMeteorFrames <= 0) {
        spawnShootingStar();
        nextMeteorFrames = 170 + Math.floor(Math.random() * 240);
      }
    }

    const tailCount = 18;
    for (let i = shootingStars.length - 1; i >= 0; i--) {
      const m = shootingStars[i];
      if (animate) {
        m.x += m.vx;
        m.y += m.vy;
        m.life += 1;
      }
      const progress = m.life / m.maxLife;
      if (progress >= 1) {
        shootingStars.splice(i, 1);
        continue;
      }
      const fade = progress < 0.15 ? progress / 0.15 : 1 - (progress - 0.15) / 0.85;
      for (let seg = tailCount - 1; seg >= 0; seg--) {
        const sx = snap(m.x - m.vx * seg * 1.15);
        const sy = snap(m.y - m.vy * seg * 1.15);
        const segAlpha = fade * Math.pow(1 - seg / tailCount, 1.35);
        if (segAlpha <= 0.03) continue;
        ctx.globalAlpha = segAlpha;
        ctx.fillStyle = seg === 0 ? "#ffffff" : seg <= 3 ? "#fef08a" : seg <= 10 ? "#93c5fd" : "#60a5fa";
        ctx.fillRect(sx, sy, P, P);
      }
      const hx = snap(m.x);
      const hy = snap(m.y);
      ctx.globalAlpha = fade * 0.65;
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(hx - P, hy, P, P);
      ctx.fillRect(hx + P, hy, P, P);
      ctx.fillRect(hx, hy - P, P, P);
      ctx.fillRect(hx, hy + P, P, P);
    }
    ctx.globalAlpha = 1;
  }

  function spawnUfo() {
    const fromLeft = Math.random() > 0.5;
    const dir: 1 | -1 = fromLeft ? 1 : -1;
    const baseY = snap(height * (0.14 + Math.random() * 0.14));
    const targetX = fromLeft ? snap(width * 0.15) : snap(width * 0.78);
    ufo = {
      x: fromLeft ? -140 : width + 140,
      y: baseY,
      baseY,
      targetX,
      dir,
      vx: dir * 2.8,
      phase: "enter",
      timer: 0,
      tick: 0,
    };
  }

  function drawUfo(animate: boolean) {
    if (!ctx) return;
    if (animate && !ufo) {
      if (ufoCooldownFrames > 0) {
        ufoCooldownFrames -= 1;
      } else if (Math.random() < 0.00055) {
        spawnUfo();
      }
    }
    if (!ufo) return;

    if (animate) {
      ufo.tick += 1;
      if (ufo.phase === "enter") {
        const dist = (ufo.targetX - ufo.x) * ufo.dir;
        ufo.vx = ufo.dir * Math.max(0.9, Math.min(3.4, dist * 0.045));
        ufo.x += ufo.vx;
        ufo.y = ufo.baseY + Math.sin(ufo.tick * 0.14) * P;
        if (dist <= 8) {
          ufo.phase = "hover";
          ufo.timer = 100;
          ufo.vx = 0;
        }
      } else if (ufo.phase === "hover") {
        ufo.timer -= 1;
        ufo.y = ufo.baseY + Math.sin(ufo.tick * 0.18) * (P * 1.5);
        if (ufo.timer <= 0) {
          ufo.phase = "zip";
          ufo.vx = ufo.dir * 4;
        }
      } else {
        ufo.vx *= 1.16;
        ufo.x += ufo.vx;
        if (ufo.x < -280 || ufo.x > width + 280) {
          ufo = null;
          ufoCooldownFrames = 1800 + Math.floor(Math.random() * 2400);
          return;
        }
      }
    }

    const px = snap(ufo.x);
    const py = snap(ufo.y);

    if (ufo.phase === "zip") {
      const trailLen = snap(Math.min(240, Math.abs(ufo.vx) * 6));
      const tx = ufo.dir === 1 ? px - trailLen : px + 96;
      ctx.fillStyle = "rgba(125, 249, 255, 0.34)";
      ctx.fillRect(tx, py + 16, trailLen, 16);
      ctx.fillStyle = "rgba(255, 255, 255, 0.62)";
      ctx.fillRect(tx, py + 20, trailLen, 8);
    }

    if (ufo.phase === "hover" && ufo.timer > 18 && ufo.timer < 84) {
      ctx.fillStyle = "rgba(94, 234, 212, 0.2)";
      ctx.fillRect(px + 28, py + 44, 40, 28);
      ctx.fillStyle = "rgba(94, 234, 212, 0.15)";
      ctx.fillRect(px + 16, py + 72, 64, 36);
      ctx.fillStyle = "rgba(94, 234, 212, 0.1)";
      ctx.fillRect(px + 4, py + 108, 88, 44);
    }

    ctx.fillStyle = "#050811";
    ctx.fillRect(px + 28, py - P, 40, 8);
    ctx.fillRect(px + 20, py + P, 56, 16);
    ctx.fillRect(px + 8, py + 12, 80, 12);
    ctx.fillRect(px - P, py + 16, 104, 16);
    ctx.fillRect(px + 12, py + 28, 72, 12);
    ctx.fillRect(px + 28, py + 36, 40, 8);

    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(px + 32, py, 32, P);
    ctx.fillStyle = "#67e8f9";
    ctx.fillRect(px + 24, py + P, 48, 12);
    ctx.fillStyle = "#ecfeff";
    ctx.fillRect(px + 32, py + P, 16, P);
    ctx.fillRect(px + 28, py + P * 2, 8, P);

    ctx.fillStyle = "#e2e8f0";
    ctx.fillRect(px + 12, py + 16, 72, P);
    ctx.fillStyle = "#cbd5e1";
    ctx.fillRect(px, py + 20, 96, 8);
    ctx.fillStyle = "#64748b";
    ctx.fillRect(px + 16, py + 28, 64, 8);
    ctx.fillStyle = "#334155";
    ctx.fillRect(px + 32, py + 36, 32, P);

    ctx.fillStyle = "#5eead4";
    ctx.fillRect(px + 40, py + 36, 16, P);

    const lights = ["#5eead4", "#fde047", "#f472b6", "#60a5fa"];
    const shift = Math.floor(ufo.tick / 7);
    const lightXs = [8, 26, 44, 62, 80];
    for (let i = 0; i < lightXs.length; i++) {
      ctx.fillStyle = lights[(shift + i) % lights.length];
      ctx.fillRect(px + lightXs[i], py + 20, 8, 8);
    }
  }

  function renderFrame(animate: boolean) {
    if (!ctx) return;
    const mode = props.mode;
    const theme = THEMES[mode];
    const groundY = snap(height - 72);

    drawSky(theme, groundY);
    drawCelestial(mode, theme);

    if (theme.starsAlpha > 0) {
      const maxStarY = mode === "night" ? height : height * 0.28;
      for (const star of stars) {
        if (animate) {
          star.alpha += star.speed * star.dir;
          if (star.alpha >= 0.88) {
            star.alpha = 0.88;
            star.dir = -1;
          } else if (star.alpha <= 0.18) {
            star.alpha = 0.18;
            star.dir = 1;
          }
        }
        if (star.y > maxStarY) continue;
        ctx.globalAlpha = star.alpha * theme.starsAlpha;
        ctx.fillStyle = star.color;
        ctx.fillRect(star.x, star.y, star.size, star.size);
      }
      ctx.globalAlpha = 1;
    }

    if (mode === "night") {
      drawShootingStars(animate);
      drawUfo(animate);
    }

    for (const cloud of clouds) {
      if (animate) {
        cloud.x += cloud.speed;
        if (cloud.x > width + 48) cloud.x = -cloud.w - 48;
      }
      drawCloud(cloud, theme);
    }

    drawHorizonMist(theme, groundY);
    drawTowers(mode, theme, groundY);
    drawHqBuilding(theme, groundY);
    drawGround(theme, groundY);

    for (const lane of [0, 1] as const) {
      for (const car of cars) {
        if (car.lane !== lane) continue;
        if (animate) {
          car.x += car.speed * car.dir;
          if (car.dir === 1 && car.x > width + 80) car.x = -80;
          if (car.dir === -1 && car.x < -80) car.x = width + 80;
        }
        drawCar(car, mode, theme, groundY);
      }
    }
  }

  drawOnce = () => renderFrame(false);

  function loop() {
    renderFrame(true);
    rafId = window.requestAnimationFrame(loop);
  }

  buildScene();
  if (reducedMotion) {
    renderFrame(false);
  } else {
    loop();
  }

  resizeObserver = new ResizeObserver(() => {
    buildScene();
    if (reducedMotion) renderFrame(false);
  });
  resizeObserver.observe(canvas);
});

onBeforeUnmount(() => {
  window.cancelAnimationFrame(rafId);
  resizeObserver?.disconnect();
  drawOnce = null;
});
</script>

<template>
  <canvas ref="canvas" class="landing-canvas" aria-hidden="true"></canvas>
</template>

<style scoped>
canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
  z-index: 0;
  image-rendering: pixelated;
}
</style>
