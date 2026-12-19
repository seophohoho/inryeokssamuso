<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from "vue";
import type { Link } from "@/game/net/link";
import PixelCityCanvas from "@/features/accounts/PixelCityCanvas.vue";
import { useCityTime } from "@/features/accounts/cityTime";
import ChannelPanel from "./ChannelPanel.vue";

defineProps<{ link: Link }>();
const emit = defineEmits<{ logout: [] }>();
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
    <h1>
      <img src="/landing/title_logo_4x.png" width="648" height="140" alt="인력싸무소" />
      <svg class="sparkles" viewBox="0 0 192 42" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
        <path d="M6 8h2v4h2v2h4v2h-4v2H8v4H6v-4H4v-2H0v-2h4v-2h2zM181 24h2v3h2v2h3v2h-3v2h-2v3h-2v-3h-2v-2h-3v-2h3v-2h2z" />
        <path fill="#fff" d="M6 14h2v2H6zm175 15h2v2h-2zM9 28h2v2h2v2h-2v2H9v-2H7v-2h2zm175-23h2v3h3v2h-3v3h-2v-3h-3V8h3z" />
      </svg>
    </h1>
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
  gap: clamp(36px, 9svh, 104px);
  padding: 24px 16px max(24px, 17svh);
  overflow: auto;
  background: #19264b;
  color: var(--ink);
  font: 24px/1.25 "Galmuri11-Bold", monospace;
  user-select: none;
}

h1 {
  position: relative;
  width: min(79vw, 80svh, 648px);
  margin: 0;
  flex: none;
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
  gap: clamp(20px, 5svh, 54px);
  padding-bottom: max(24px, 9svh);
}

.picking h1 {
  width: min(74vw, 62svh, 486px);
}

@media (max-width: 720px) and (min-height: 561px) {
  .game-menu:not(.picking) {
    gap: 6svh;
    padding-bottom: min(36svh, 320px);
  }
}

@media (max-height: 560px) {
  .game-menu {
    padding-block: 16px;
    gap: 20px;
  }

  button, .play {
    height: 48px;
    font-size: 20px;
  }

  .picking h1 {
    display: none;
  }
}
</style>
