<script setup lang="ts">
import { onMounted, ref } from "vue";
import { fetchHealth } from "./api";

const result = ref("확인 중");

onMounted(async () => {
  try {
    const { data } = await fetchHealth();
    result.value = `API ${data.status}, DB ${data.database}`;
  } catch (error) {
    result.value = error instanceof Error ? error.message : String(error);
  }
});
</script>

<template>
  <section>
    <h1>상태 확인</h1>
    <p>{{ result }}</p>
  </section>
</template>
