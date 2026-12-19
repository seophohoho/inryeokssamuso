<script setup lang="ts">
import { onBeforeUnmount, onMounted, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import { startWorld } from "@/game/startWorld";
import { useAuthStore } from "@/shared/auth/store";

const host = useTemplateRef<HTMLDivElement>("host");
const router = useRouter();
const auth = useAuthStore();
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
  if (host.value && auth.me) stop = startWorld(host.value, auth.me, logout, onboarded);
});
onBeforeUnmount(() => stop());
</script>

<template>
  <div ref="host" style="position: fixed; inset: 0; background: #2e2e30"></div>
</template>
