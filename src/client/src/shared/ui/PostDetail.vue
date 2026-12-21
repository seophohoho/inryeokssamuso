<script setup lang="ts">
import PostTags from "./PostTags.vue";

export interface DetailRow {
  label: string;
  value?: string | null;
  tags?: string[];
  hideWhenEmpty?: boolean;
}

const isEmpty = (row: DetailRow) => (row.tags ? row.tags.length === 0 : !row.value);

defineProps<{
  title: string;
  badge?: string | null;
  meta?: string[];
  body?: string | null;
  rows?: DetailRow[];
}>();
</script>

<template>
  <article class="post-detail">
    <header class="post-head">
      <h1>{{ title }}</h1>
      <span v-if="badge" class="post-badge">{{ badge }}</span>
    </header>
    <p v-if="meta?.length" class="post-meta">{{ meta.join(" · ") }}</p>
    <p v-if="body" class="post-body">{{ body }}</p>
    <dl v-if="rows?.length" class="post-groups">
      <template v-for="row in rows" :key="row.label">
        <template v-if="!(row.hideWhenEmpty && isEmpty(row))">
          <dt>{{ row.label }}</dt>
          <dd>
            <PostTags v-if="row.tags?.length" :items="row.tags" />
            <template v-else>{{ row.value || "-" }}</template>
          </dd>
        </template>
      </template>
    </dl>
    <div v-if="$slots.actions" class="post-actions"><slot name="actions" /></div>
    <p v-if="$slots.note" class="post-note"><slot name="note" /></p>
  </article>
</template>

<style scoped>
.post-detail {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 24px;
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

h1 {
  margin: 0;
  overflow-wrap: anywhere;
}

.post-badge {
  flex-shrink: 0;
  padding: 2px 10px;
  border-radius: 999px;
  background: var(--ok-bg);
  color: var(--ok);
  font-size: 0.85rem;
  font-weight: 600;
}

p {
  margin: 0;
}

.post-meta {
  color: var(--muted);
}

.post-body {
  white-space: pre-line;
  overflow-wrap: anywhere;
}

.post-groups {
  display: grid;
  grid-template-columns: max-content 1fr;
  align-items: center;
  gap: 8px 16px;
  margin: 0;
}

dt {
  font-weight: 600;
}

dd {
  margin: 0;
}

.post-actions {
  display: flex;
  gap: 8px;
}

.post-note {
  color: var(--muted);
  font-size: 0.85rem;
}
</style>
