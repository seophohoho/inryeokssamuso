<script setup lang="ts">
import { RouterLink } from "vue-router";
import PostTags from "./PostTags.vue";

defineProps<{
  to: string;
  title: string;
  badge?: string | null;
  meta?: string[];
  body?: string | null;
  tags?: string[];
  footer?: string | null;
}>();
</script>

<template>
  <li class="post-card">
    <div class="post-head">
      <h2>
        <RouterLink :to="to">{{ title }}</RouterLink>
      </h2>
      <span v-if="badge" class="post-badge">{{ badge }}</span>
    </div>
    <p v-if="meta?.length" class="post-meta">{{ meta.join(" · ") }}</p>
    <p v-if="body" class="post-body">{{ body }}</p>
    <PostTags v-if="tags?.length" :items="tags" />
    <p v-if="footer" class="post-foot">{{ footer }}</p>
  </li>
</template>

<style scoped>
.post-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px 20px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius);
}

.post-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

h2 {
  margin: 0;
  overflow-wrap: anywhere;
}

h2 a {
  color: var(--text);
  text-decoration: none;
}

h2 a:hover {
  color: var(--accent);
}

.post-badge {
  flex-shrink: 0;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--ok-bg);
  color: var(--ok);
  font-size: 0.8rem;
  font-weight: 600;
}

p {
  margin: 0;
}

.post-meta,
.post-foot {
  color: var(--muted);
  font-size: 0.9rem;
}

.post-body {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  overflow-wrap: anywhere;
}
</style>
