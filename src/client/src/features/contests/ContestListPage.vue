<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import type { ContestSummary, PageMeta } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { fetchContests, pageSize, type ContestFilters } from "./api";
import PostCard from "@/shared/ui/PostCard.vue";
import { applyPeriod, applyStatus, kindLabel, kindLabels } from "./format";
import { readFilters, toQuery } from "./query";

const route = useRoute();
const router = useRouter();

const filters = ref<ContestFilters>(readFilters(route.query));
const items = ref<ContestSummary[]>([]);
const total = ref(0);
const loading = ref(true);
const errorMessage = ref("");
let latestRequest = 0;

const pageCount = computed(() => Math.max(1, Math.ceil(total.value / pageSize)));

async function load() {
  const current = ++latestRequest;
  loading.value = true;
  errorMessage.value = "";
  try {
    const { data, meta } = await fetchContests(readFilters(route.query));
    if (current !== latestRequest) return;
    items.value = data.items;
    total.value = (meta as PageMeta).total;
  } catch (error) {
    if (current !== latestRequest) return;
    items.value = [];
    total.value = 0;
    errorMessage.value = describeError(error).message;
  } finally {
    if (current === latestRequest) loading.value = false;
  }
}

function apply(page = 1) {
  const query = toQuery({ ...filters.value, keyword: filters.value.keyword.trim(), page });
  router.push({ path: "/contests", query });
}

watch(
  () => route.fullPath,
  () => {
    if (route.path !== "/contests") return;
    filters.value = readFilters(route.query);
    load();
  },
  { immediate: true },
);
</script>

<template>
  <section>
    <h1>공모전·행사</h1>

    <form class="filters" @submit.prevent="apply()">
      <label class="sr-only" for="contest-keyword">검색어</label>
      <input id="contest-keyword" v-model="filters.keyword" type="search" maxlength="100" placeholder="검색어" />
      <button type="submit" class="button">검색</button>
      <label>
        종류
        <select v-model="filters.kind" @change="apply()">
          <option value="">전체</option>
          <option v-for="(label, value) in kindLabels" :key="value" :value="value">{{ label }}</option>
        </select>
      </label>
      <label class="check"><input v-model="filters.devOnly" type="checkbox" @change="apply()" /> 개발 관련만</label>
      <label class="check"><input v-model="filters.openOnly" type="checkbox" @change="apply()" /> 접수 중만</label>
      <label>
        정렬
        <select v-model="filters.sort" @change="apply()">
          <option value="latest">최신</option>
          <option value="deadline">마감 임박</option>
        </select>
      </label>
    </form>

    <p v-if="loading" class="muted" role="status">불러오는 중입니다.</p>
    <div v-else-if="errorMessage" class="notice notice-error" role="alert">
      {{ errorMessage }}
      <button type="button" class="button-quiet" @click="load">다시 시도</button>
    </div>
    <p v-else-if="items.length === 0" class="empty">조건에 맞는 공모전이 없습니다.</p>
    <template v-else>
      <p class="muted">총 {{ total }}건</p>
      <ul class="cards">
        <PostCard
          v-for="item in items"
          :key="item.id"
          :to="`/contests/${item.id}`"
          :title="item.source_title"
          :badge="applyStatus(item.apply_starts_on, item.apply_ends_on)"
          :meta="[kindLabel(item.kind)]"
          :body="item.summary ?? '-'"
          :rows="[
            { label: '주최', value: item.organizer ?? '-' },
            { label: '접수', value: applyPeriod(item.apply_starts_on, item.apply_ends_on) },
          ]"
          :tags="item.technologies.map((technology) => technology.name)"
        />
      </ul>
    </template>

    <nav v-if="!loading && !errorMessage && (pageCount > 1 || filters.page > 1)" class="pager" aria-label="페이지">
      <button type="button" class="button-quiet" :disabled="filters.page <= 1" @click="apply(filters.page - 1)">이전</button>
      <span>{{ filters.page }} / {{ pageCount }}</span>
      <button type="button" class="button-quiet" :disabled="filters.page >= pageCount" @click="apply(filters.page + 1)">
        다음
      </button>
    </nav>
  </section>
</template>

<style scoped>
.filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin: 16px 0;
}

.filters input[type="search"] {
  flex: 1;
  min-width: 200px;
}

.filters input[type="search"],
.filters select {
  padding: 8px 10px;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  font: inherit;
  background: #fff;
}

.cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 0;
  list-style: none;
}

.pager {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
}
</style>
