<script setup lang="ts">
defineProps<{ items: string[] }>();
</script>

<template>
  <ul class="tags">
    <li v-for="item in items" :key="item">{{ item }}</li>
  </ul>
</template>

<style scoped>
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  padding: 2px 10px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: #f1f3f7;
  font-size: 0.85rem;
}
</style>
