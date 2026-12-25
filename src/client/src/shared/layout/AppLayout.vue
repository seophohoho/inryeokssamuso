<script setup lang="ts">
import { computed, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { useAuthStore } from "@/shared/auth/store";

const router = useRouter();
const auth = useAuthStore();
const leaving = ref(false);

const menu = computed(() =>
  router
    .getRoutes()
    .filter((route) => route.meta.menu)
    .map((route) => ({ path: route.path, ...route.meta.menu! }))
    .sort((a, b) => a.order - b.order),
);

async function logout() {
  leaving.value = true;
  try {
    await auth.logout();
  } finally {
    leaving.value = false;
    router.push("/login");
  }
}
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <RouterLink to="/" class="app-title">인력싸무소</RouterLink>
      <nav class="app-menu">
        <RouterLink v-for="item in menu" :key="item.path" :to="item.path">{{ item.label }}</RouterLink>
      </nav>
      <div class="app-user" v-if="auth.me">
        <span>{{ auth.me.nickname ?? "이름 없음" }}</span>
        <button type="button" class="button-quiet" :disabled="leaving" @click="logout">로그아웃</button>
      </div>
    </header>
    <main class="app-body">
      <slot />
    </main>
  </div>
</template>
