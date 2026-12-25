<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from "vue";
import { PATCH_NOTES } from "@/game/links";
import type { Link } from "@/game/net/link";
import { hasNews, seeNews } from "@/game/notes";
import { appVersion } from "@/game/version";
import PixelCityCanvas from "@/features/accounts/PixelCityCanvas.vue";
import { useCityTime } from "@/features/accounts/cityTime";
import RepositoryLink from "@/features/github/RepositoryLink.vue";
import ChannelPanel from "./ChannelPanel.vue";
import { splashes } from "./splashes";

defineProps<{ link: Link }>();
const emit = defineEmits<{ logout: [] }>();
const splash = splashes.length ? splashes[Math.floor(Math.random() * splashes.length)] : null;
const time = useCityTime();
const picking = ref(false);
const leaving = ref(false);
const isNew = ref(hasNews());
const play = useTemplateRef<HTMLButtonElement>("play");

async function back() {
  picking.value = false;
  await nextTick();
  play.value?.focus();
}

function readNotes() {
  seeNews();
  isNew.value = false;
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
      </h1>
      <span class="version">v{{ appVersion }}</span>
      <span v-if="splash" class="splash" :class="{ quote: splash.author }">
        <template v-if="splash.author">
          <q :cite="splash.source">{{ splash.text }}</q>
          <small>— {{ splash.author }}</small>
        </template>
        <template v-else>{{ splash.text }}</template>
      </span>
    </div>
    <ChannelPanel v-if="picking" class="channels" :link="link" @back="back" />
    <div class="actions">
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
    <div class="links">
      <RepositoryLink class="link" />
      <a
        class="link"
        :href="PATCH_NOTES"
        target="_blank"
        rel="noopener noreferrer"
        :aria-label="isNew ? '패치노트, 새 버전 있음 (새 탭에서 열림)' : '패치노트 (새 탭에서 열림)'"
        @click="readNotes"
        @auxclick.middle="readNotes"
      >
        <svg width="22" height="26" viewBox="0 0 11 13" fill="currentColor" fill-rule="evenodd" shape-rendering="crispEdges" aria-hidden="true">
          <path d="M0 0h8v1h1v1h1v1h1v10H0zM2 3h4v1H2zM2 6h7v1H2zM2 9h7v1H2z" />
        </svg>
        <span>패치노트</span>
        <svg v-if="isNew" class="badge" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true">
          <path fill="#14192d" d="M3 0h6v1h2v2h1v6h-1v2H9v1H3v-1H1V9H0V3h1V1h2z" />
          <path fill="#cc602c" d="M3 1h6v1h1v1h1v6h-1v1H9v1H3v-1H2V9H1V3h1V2h1z" />
          <path fill="#824034" d="M10 3h1v6h-1zM9 9h1v1H9zM4 10h5v1H4z" />
          <path fill="#f09e3e" d="M3 1h5v1H3zM2 2h1v1H2zM1 3h1v5H1z" />
          <path fill="white" d="M5 2h2v5H5zM5 8h2v2H5z" />
        </svg>
      </a>
    </div>
  </main>
</template>

<style scoped>
.game-menu {
  --ink: #14192d;
  --title-offset: -130px;
  --title-y: -8px;
  --bottom: max(24px, 17svh);
  position: fixed;
  inset: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  grid-template-rows: 1fr auto auto 1fr var(--bottom);
  justify-items: center;
  padding: 24px 16px 0;
  overflow: auto;
  background: #19264b;
  color: var(--ink);
  font: 24px/1.25 "Galmuri11-Bold", monospace;
  user-select: none;
}

.title {
  position: relative;
  grid-row: 2;
  top: var(--title-y);
  container-type: inline-size;
  width: min(79vw, 80svh, 648px);
  margin-bottom: clamp(48px, 13svh, 110px);
}

h1 {
  margin: 0;
  filter: drop-shadow(0 6px 0 rgb(14 22 52 / 22%));
}

img {
  display: block;
  width: 100%;
  height: auto;
  image-rendering: pixelated;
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
  top: 90%;
  right: max(-17%, 50% - 50vw + 12px);
  font-size: max(14px, 5cqw);
  color: #ffe34d;
  rotate: -25deg;
}

.splash.quote {
  font-size: max(13px, 3.9cqw);
  text-align: right;
}

.splash q {
  quotes: none;
}

.splash small {
  display: block;
  width: fit-content;
  margin: 0.2em 0 0 auto;
  font-size: max(11px, 0.7em);
  color: #f4f7ff;
  -webkit-text-stroke-width: 0.18em;
  text-shadow: 0 0.13em var(--ink);
}

@media (max-height: 430px) {
  .splash.quote {
    top: 84%;
    font-size: 12px;
  }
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
  grid-row: 3;
  position: relative;
  display: grid;
  width: min(76vw, 280px);
  gap: 16px;
  filter: drop-shadow(0 5px 0 rgb(14 22 52 / 24%));
}

button, .link {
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

.links {
  grid-row: 5;
  position: relative;
  align-self: end;
  display: flex;
  justify-content: center;
  gap: 12px;
  margin-bottom: 20px;
}

.link {
  position: relative;
  flex: none;
  gap: 10px;
  height: 52px;
  padding-inline: 12px;
  font-size: 20px;
  text-decoration: none;
}

.badge {
  position: absolute;
  top: -14px;
  right: -16px;
  width: 24px;
  height: 24px;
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

button:is(:hover, :focus-visible):enabled, .link:is(:hover, :focus-visible) {
  transform: translateY(-3px);
  filter: brightness(1.1);
}

button:focus-visible, .link:focus-visible {
  outline: 4px solid #ffdc63;
  outline-offset: -4px;
}

button:active:enabled, .link:active {
  transform: translateY(3px);
}

.picking :is(.actions, .links) {
  visibility: hidden;
}

.channels {
  --panel-y: calc(var(--title-y) + 20px);
  position: absolute;
  grid-area: 3 / 1 / -1 / 2;
  inset-inline: 0;
  margin-inline: auto;
  top: var(--panel-y);
  max-height: calc(100% - var(--panel-y) - 16px);
}

@media (min-width: 721px) {
  .game-menu {
    --title-y: clamp(var(--title-offset), min(36px - 18svh, 80px - 26svh), -8px);
  }
}

@media (max-width: 720px) and (min-height: 561px) {
  .game-menu {
    --title-y: clamp(var(--title-offset), max(120px - 28svh, 80px + 15vmin - 32svh), -8px);
    --bottom: min(36svh, 320px);
  }

  .title {
    margin-bottom: max(50px, 13vmin, 6svh);
  }
}

@media (max-height: 560px) {
  .game-menu {
    --bottom: 60px;
    padding-top: 16px;
  }

  button, .play {
    height: 48px;
    font-size: 20px;
  }

  .links {
    margin-bottom: 8px;
  }

  .link {
    height: 40px;
  }
}
</style>
