<script setup lang="ts">
import { onBeforeUnmount, onMounted, shallowRef, useTemplateRef } from "vue";
import { useRoute, useRouter } from "vue-router";
import type { Link } from "@/game/net/link";
import { missing } from "@/game/realtime";
import { startWorld } from "@/game/startWorld";
import { isSeason } from "@/game/world/season";
import { isWeather } from "@/game/world/weather";
import { useAuthStore } from "@/shared/auth/store";
import { isTimeOfDay } from "@/shared/timeOfDay";
import GameMenu from "./GameMenu.vue";

const menu = shallowRef<Link>();
const host = useTemplateRef<HTMLDivElement>("host");
const router = useRouter();
const { time, season, weather } = useRoute().query;
const fixed = { time: isTimeOfDay(time) ? time : null, season: isSeason(season) ? season : null, weather: isWeather(weather) ? weather : null };
const auth = useAuthStore();
const problem = missing.length ? `설정 값이 없습니다: ${missing.join(", ")}. 화면 서버를 다시 시작해 주세요.` : "";
let game: ReturnType<typeof startWorld> | undefined;

function setMenu(link?: Link) {
  menu.value = link;
}

async function logout() {
  try {
    await auth.logout();
  } finally {
    router.push("/login");
  }
}

function leaveReplaced() {
  auth.endReplaced();
  router.push("/login").catch(() => location.assign("/login"));
}

const refreshMe = () => void auth.reload().catch(() => {});

function tap({ target }: MouseEvent) {
  if (target instanceof Element && target.closest("button:enabled, a")) game?.click();
}

onMounted(() => {
  if (!problem && host.value && auth.me) game = startWorld(host.value, auth.me, { logout, leaveReplaced, refreshMe, setMenu }, fixed);
});
onBeforeUnmount(() => game?.stop());
</script>

<template>
  <div ref="host" style="position: fixed; inset: 0; background: #2e2e30">
    <p v-if="problem" style="margin: 0; padding: 24px; color: #f1ece0">{{ problem }}</p>
  </div>
  <GameMenu v-if="menu" :link="menu" @click.capture="tap" @logout="logout" />
</template>
