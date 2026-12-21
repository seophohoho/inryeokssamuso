<script setup lang="ts">
import { RouterLink } from "vue-router";
</script>

<template>
  <h1>페이지를 찾을 수 없습니다</h1>
  <p class="muted">주소가 바뀌었거나 없는 페이지입니다.</p>
  <RouterLink to="/" class="button-link">홈으로</RouterLink>
</template>
