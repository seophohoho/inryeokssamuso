<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from "vue";
import type { Link } from "@/game/net/link";
import PixelCityCanvas from "@/features/accounts/PixelCityCanvas.vue";
import { useCityTime } from "@/features/accounts/cityTime";
import { version } from "../../../package.json";
import ChannelPanel from "./ChannelPanel.vue";

defineProps<{ link: Link }>();
const emit = defineEmits<{ logout: [] }>();
const splashes = [
  "오늘부터 한 팀!",
  "버그도 팀원인가요?",
  "같이 짤래, 코드?",
  "오늘도 잔디 한 칸!",
  "빌드 한 번에 성공!",
  "회의는 딱 5분만!",
  "내 로컬에선 됐는데!",
  "열람실 옆자리 비었어!",
];
const splash = splashes[Math.floor(Math.random() * splashes.length)];
const time = useCityTime();
const picking = ref(false);
const leaving = ref(false);
const play = useTemplateRef<HTMLButtonElement>("play");

async function back() {
  picking.value = false;
  await nextTick();
  play.value?.focus();
}

function logout() {
  leaving.value = true;
  emit("logout");
}
</script>

<template>
  <main class="game-menu" :class="{ picking }">
    <PixelCityCanvas :mode="time" />
    <div class="title">
      <h1>
        <img src="/landing/title_logo_4x.png" width="648" height="140" alt="인력싸무소" />
        <svg class="sparkles" viewBox="0 0 192 42" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
          <path d="M6 8h2v4h2v2h4v2h-4v2H8v4H6v-4H4v-2H0v-2h4v-2h2zM181 24h2v3h2v2h3v2h-3v2h-2v3h-2v-3h-2v-2h-3v-2h3v-2h2z" />
          <path fill="#fff" d="M6 14h2v2H6zm175 15h2v2h-2zM9 28h2v2h2v2h-2v2H9v-2H7v-2h2zm175-23h2v3h3v2h-3v3h-2v-3h-3V8h3z" />
        </svg>
      </h1>
      <span class="version">v{{ version }}</span>
      <span class="splash">{{ splash }}</span>
    </div>
    <ChannelPanel v-if="picking" :link="link" @back="back" />
    <div v-else class="actions">
      <button ref="play" type="button" class="play" :disabled="leaving" @click="picking = true">
        <svg viewBox="0 0 8 9" aria-hidden="true">
          <path d="M0 0h2v1h2v1h1v1h2v1h1v1H7v1H5v1H4v1H2v1H0z" />
        </svg>
        입장하기
      </button>
      <button type="button" :disabled="leaving" @click="logout">
        <svg viewBox="0 0 11 11" aria-hidden="true">
          <path d="M0 0h6v2H2v7h4v2H0zM7 2h1v1h1v1h1v1h1v1h-1v1H9v1H8v1H7V7H4V4h3z" />
        </svg>
        로그아웃
      </button>
    </div>
  </main>
</template>

<style scoped>
.game-menu {
  --ink: #14192d;
  position: fixed;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  justify-content: safe center;
  gap: clamp(42px, 11svh, 104px);
  padding: 24px 16px max(24px, 17svh);
  overflow: auto;
  background: #19264b;
  color: var(--ink);
  font: 24px/1.25 "Galmuri11-Bold", monospace;
  user-select: none;
}

.title {
  position: relative;
  container-type: inline-size;
  width: min(79vw, 80svh, 648px);
  flex: none;
}

h1 {
  position: relative;
  margin: 0;
  filter: drop-shadow(0 6px 0 rgb(14 22 52 / 22%));
}

img {
  display: block;
  width: 100%;
  height: auto;
  image-rendering: pixelated;
}

.sparkles {
  position: absolute;
  inset: 0 -12%;
  width: 124%;
  color: #ffda59;
  filter: drop-shadow(0 3px 0 #b07338);
}

.version,
.splash {
  position: absolute;
  white-space: nowrap;
  paint-order: stroke fill;
  -webkit-text-stroke: 0.18em var(--ink);
  text-shadow: 0 0.13em var(--ink);
}

.version {
  top: calc(100% + 0.4em);
  left: 2.5%;
  font-size: max(12px, 3.4cqw);
  color: #f4f7ff;
}

.splash {
  top: calc(100% - 0.2em);
  right: 0;
  font-size: max(14px, 5cqw);
  color: #ffe34d;
  rotate: -15deg;
}

@media (prefers-reduced-motion: no-preference) {
  .splash {
    animation: pulse 500ms ease-in-out infinite alternate;
  }
}

@keyframes pulse {
  from { scale: 0.96; }
  to { scale: 1.04; }
}

.actions {
  position: relative;
  display: grid;
  width: min(76vw, 280px);
  gap: 16px;
  filter: drop-shadow(0 5px 0 rgb(14 22 52 / 24%));
}

button {
  --face: #f4f7ff;
  --top: white;
  --base: #97a6c9;
  margin: 4px 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  height: 60px;
  padding: 0 0 4px;
  border: none;
  color: #273755;
  cursor: pointer;
  background: var(--face);
  box-shadow:
    inset 0 4px var(--top), inset 0 -8px var(--base),
    -8px 0 0 -4px var(--face), 8px 0 0 -4px var(--face),
    0 -4px var(--ink), 0 4px var(--ink),
    -4px 0 var(--ink), 4px 0 var(--ink),
    -12px 0 0 -4px var(--ink), 12px 0 0 -4px var(--ink);
}

.play {
  --face: #3266f0;
  --top: #83baff;
  --base: #1b3ca9;
  height: 68px;
  color: white;
  text-shadow: 0 3px #183999;
}

button svg {
  width: 22px;
  height: 22px;
  fill: currentColor;
  shape-rendering: crispEdges;
}

.play svg {
  filter: drop-shadow(0 3px #183999);
}

button:is(:hover, :focus-visible):enabled {
  transform: translateY(-3px);
  filter: brightness(1.1);
}

button:focus-visible {
  outline: 4px solid #ffdc63;
  outline-offset: -4px;
}

button:active:enabled {
  transform: translateY(3px);
}

.picking {
  gap: clamp(44px, 8.5svh, 68px);
  padding-bottom: max(24px, 9svh);
}

.picking .title {
  width: min(74vw, 62svh, 486px);
}

@media (max-width: 720px) and (min-height: 561px) {
  .game-menu:not(.picking) {
    gap: max(48px, 11vmin, 6svh);
    padding-bottom: min(36svh, 320px);
  }
}

@media (max-height: 560px) {
  .game-menu {
    padding-block: 16px;
  }

  button, .play {
    height: 48px;
    font-size: 20px;
  }

  .picking .title {
    display: none;
  }
}
</style>
