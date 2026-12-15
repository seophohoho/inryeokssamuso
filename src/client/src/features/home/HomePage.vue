<script setup lang="ts">
import { useAuthStore } from "@/shared/auth/store";

const auth = useAuthStore();
</script>

<template>
  <h1>{{ auth.me?.nickname }}님, 안녕하세요</h1>
  <p class="muted">SSAFY 교육생 팀 모집 서비스입니다.</p>

  <section class="card">
    <h2>내 프로필</h2>
    <p v-if="auth.me?.has_profile">프로필이 등록되어 있습니다.</p>
    <p v-else class="empty">아직 등록한 프로필이 없습니다. 프로필 등록 화면은 준비 중입니다.</p>
  </section>
</template>
