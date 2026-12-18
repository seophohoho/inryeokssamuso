<script setup lang="ts">
import { ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import type { ContestDetail } from "@shared/types/contracts";
import { describeError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { fetchContest } from "./api";
import PostDetail from "@/shared/ui/PostDetail.vue";
import { applyPeriod, applyStatus, kindLabel, listLabel, safeLink } from "./format";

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
    <PostDetail
      v-else-if="contest"
      :title="contest.source_title"
      :badge="applyStatus(contest.apply_starts_on, contest.apply_ends_on)"
      :meta="[kindLabel(contest.kind)]"
      :body="contest.summary ?? contest.source_description ?? '설명이 없습니다.'"
      :rows="[
        { label: '주최', value: contest.organizer },
        { label: '접수', value: applyPeriod(contest.apply_starts_on, contest.apply_ends_on) },
        { label: '참가 조건', value: listLabel(contest.eligibility) },
        { label: '분야', value: contest.field_raw ?? listLabel(contest.field), hideWhenEmpty: true },
        { label: '지역', value: contest.region_raw ?? contest.region, hideWhenEmpty: true },
        { label: '활동 기간', value: contest.activity_period, hideWhenEmpty: true },
        { label: '혜택·상금', value: contest.prize, hideWhenEmpty: true },
        { label: '기술', tags: contest.technologies.map((technology) => technology.name), hideWhenEmpty: true },
      ]"
    >
      <template v-if="safeLink(contest.source_url)" #actions>
        <a class="button-link" :href="contest.source_url" target="_blank" rel="noopener noreferrer">원문 보기</a>
      </template>
      <template #note>
        출처:
        <a v-if="safeLink(contest.source_url)" :href="contest.source_url" target="_blank" rel="noopener noreferrer">공모아뷰</a>
        <template v-else>공모아뷰</template>
        · 공고는 여러 공개 출처를 정리한 정보라 원문과 다를 수 있으니 지원 전에 원문을 확인해 주세요.
      </template>
    </PostDetail>
  </section>
</template>
