<script setup lang="ts">
import { ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import type { ContestDetail } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { fetchContest } from "./api";
import { applyPeriod, kindLabel, safeLink } from "./format";

const route = useRoute();
const contest = ref<ContestDetail | null>(null);
const loading = ref(true);
const missing = ref(false);
const errorMessage = ref("");
let latestRequest = 0;

async function load() {
  const id = route.params.contestId;
  if (typeof id !== "string") return;
  const current = ++latestRequest;
  loading.value = true;
  missing.value = false;
  errorMessage.value = "";
  contest.value = null;
  try {
    const { data } = await fetchContest(id);
    if (current === latestRequest) contest.value = data;
  } catch (error) {
    if (current !== latestRequest) return;
    if (error instanceof ApiRequestError && error.status === 404) missing.value = true;
    else errorMessage.value = describeError(error).message;
  } finally {
    if (current === latestRequest) loading.value = false;
  }
}

watch(() => route.params.contestId, load, { immediate: true });
</script>

<template>
  <section>
    <p><RouterLink to="/contests">← 공모전 목록</RouterLink></p>

    <p v-if="loading" class="muted" role="status">불러오는 중입니다.</p>
    <p v-else-if="missing" class="empty">없거나 삭제된 공고입니다.</p>
    <div v-else-if="errorMessage" class="notice notice-error" role="alert">
      {{ errorMessage }}
      <button type="button" class="button-quiet" @click="load">다시 시도</button>
    </div>
    <article v-else-if="contest" class="card">
      <h1>{{ contest.source_title }}</h1>
      <p class="muted">{{ kindLabel(contest.kind) }}</p>
      <dl>
        <template v-if="contest.organizer">
          <dt>주최</dt>
          <dd>{{ contest.organizer }}</dd>
        </template>
        <dt>접수</dt>
        <dd>{{ applyPeriod(contest.apply_starts_on, contest.apply_ends_on) }}</dd>
        <template v-if="contest.eligibility">
          <dt>참가 조건</dt>
          <dd>{{ contest.eligibility }}</dd>
        </template>
        <template v-if="contest.technologies.length">
          <dt>기술</dt>
          <dd>{{ contest.technologies.map((technology) => technology.name).join(", ") }}</dd>
        </template>
        <template v-if="contest.summary">
          <dt>요약</dt>
          <dd>{{ contest.summary }}</dd>
        </template>
        <template v-if="contest.source_description">
          <dt>설명</dt>
          <dd>{{ contest.source_description }}</dd>
        </template>
      </dl>
      <a v-if="safeLink(contest.source_url)" class="button-link" :href="contest.source_url" target="_blank" rel="noopener noreferrer">
        원문 보기
      </a>
      <p class="muted source-note">
        출처:
        <a v-if="safeLink(contest.source_url)" :href="contest.source_url" target="_blank" rel="noopener noreferrer">공모아뷰</a>
        <template v-else>공모아뷰</template>
        · 공고는 여러 공개 출처를 정리한 정보라 원문과 다를 수 있으니 지원 전에 원문을 확인해 주세요.
      </p>
    </article>
  </section>
</template>

<style scoped>
h1 {
  overflow-wrap: anywhere;
}

dl {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 8px 16px;
}

dt {
  font-weight: 600;
}

.source-note {
  margin-top: 16px;
  font-size: 0.875rem;
}

dd {
  margin: 0;
  white-space: pre-line;
  overflow-wrap: anywhere;
}
</style>
