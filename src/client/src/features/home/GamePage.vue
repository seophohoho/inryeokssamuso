<script setup lang="ts">
import { onBeforeUnmount, onMounted, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import { missing } from "@/game/realtime";
import { startWorld } from "@/game/startWorld";
import { useAuthStore } from "@/shared/auth/store";

const host = useTemplateRef<HTMLDivElement>("host");
const router = useRouter();
const auth = useAuthStore();
const problem = missing.length ? `설정 값이 없습니다: ${missing.join(", ")}. 화면 서버를 다시 시작해 주세요.` : "";
let stop = () => {};

async function logout() {
  try {
    await auth.logout();
  } finally {
    router.push("/login");
  }
}

const onboarded = () => void auth.reload().catch(() => {});

onMounted(() => {
  if (!problem && host.value && auth.me) stop = startWorld(host.value, auth.me, logout, onboarded);
});
onBeforeUnmount(() => stop());
</script>

<template>
  <div ref="host" style="position: fixed; inset: 0; background: #2e2e30">
    <p v-if="problem" style="margin: 0; padding: 24px; color: #f1ece0">{{ problem }}</p>
  </div>
</template>
