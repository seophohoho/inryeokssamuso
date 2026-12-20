<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useTemplateRef } from "vue";
import type { Channel } from "@shared/types/contracts";
import { fetchChannels } from "@/game/net/channels";
import type { Link } from "@/game/net/link";
import { describeError } from "@/shared/api/errors";

const { link } = defineProps<{ link: Link }>();
const emit = defineEmits<{ back: [] }>();
const close = useTemplateRef<HTMLButtonElement>("close");
const channels = ref<Channel[]>([]);
const loading = ref(false);
const joining = ref<number>();
const message = ref("");

async function load() {
  loading.value = true;
  message.value = "";
  try {
    channels.value = await fetchChannels();
    if (!channels.value.length) message.value = "열린 채널이 없습니다.";
  } catch (error) {
    channels.value = [];
    message.value = describeError(error).message;
  } finally {
    loading.value = false;
  }
}

async function join(channel: number) {
  joining.value = channel;
  message.value = "";
  await link.enter(channel);
  if (link.state === "joined") return;
  joining.value = undefined;
  if (link.state === "full") {
    await load();
    if (!message.value) message.value = "가득 찬 채널입니다.";
  } else {
    message.value = link.state === "failed" ? link.failure : "채널에 들어가지 못했습니다.";
  }
}

function exit(event: KeyboardEvent) {
  if (event.key === "Escape" && !joining.value) emit("back");
}

onMounted(() => {
  close.value?.focus();
  window.addEventListener("keydown", exit);
  void load();
});
onBeforeUnmount(() => window.removeEventListener("keydown", exit));
</script>

<template>
  <section aria-labelledby="channel-title">
    <header>
      <h2 id="channel-title">채널 선택</h2>
      <button type="button" aria-label="채널 새로고침" :disabled="loading || !!joining" @click="load">
        <svg viewBox="0 0 12 12" aria-hidden="true">
          <path d="M3 0h6v1h1v1h1V0h1v5H7V4h2V3H8V2H4v1H3v1H2v4h1v1h1v1h4V9h1V8h1V7h2v2h-1v1h-1v1H9v1H3v-1H2v-1H1V9H0V3h1V2h1V1h1z" />
        </svg>
      </button>
      <button ref="close" type="button" aria-label="채널 선택 닫기" :disabled="!!joining" @click="emit('back')">
        <svg viewBox="0 0 10 10" aria-hidden="true">
          <path d="M1 1l8 8m0-8L1 9" fill="none" stroke="currentColor" stroke-width="2" />
        </svg>
      </button>
    </header>
    <div class="list">
      <p v-if="(loading && !channels.length) || message" role="status">{{ loading ? "인원을 불러오는 중입니다." : message }}</p>
      <button
        v-for="{ channel_no, user_count, capacity } in channels"
        :key="channel_no"
        type="button"
        :disabled="user_count >= capacity || loading || !!joining"
        :class="{ full: user_count >= capacity }"
        @click="join(channel_no)"
      >
        <span>{{ channel_no }}채널</span>
        <span v-if="joining === channel_no" role="status">입장 중…</span>
        <span v-else-if="user_count >= capacity">가득 참</span>
        <span v-else>{{ user_count }} / {{ capacity }}명</span>
      </button>
    </div>
  </section>
</template>

<style scoped>
section {
  position: relative;
  width: min(100%, 388px);
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: #e3edff;
  border: 4px solid var(--ink);
  border-radius: 8px;
  box-shadow: inset 0 -5px #9daed2, 0 6px rgb(14 22 52 / 32%);
}

header, button {
  display: flex;
  align-items: center;
}

header {
  padding: 8px 10px 8px 20px;
  background: #3266f0;
  box-shadow: inset 0 4px #83baff, inset 0 -4px #1b3ca9;
  border-bottom: 3px solid var(--ink);
  color: #fff;
}

h2 {
  margin: 0 auto 0 0;
  font: inherit;
  text-shadow: 0 3px #183999;
}

button {
  cursor: pointer;
  background: transparent;
  border: none;
  color: inherit;
}

header button {
  width: 40px;
  height: 40px;
  justify-content: center;
}

svg {
  width: 20px;
  height: 20px;
  fill: currentColor;
  shape-rendering: crispEdges;
}

button:disabled {
  cursor: default;
  opacity: 0.6;
}

button:focus-visible {
  outline: 3px solid #ffd04b;
  outline-offset: -3px;
}

header button:enabled:hover {
  background: #1b3ca9;
}

.list {
  display: grid;
  gap: 8px;
  padding: 14px 14px 18px;
  overflow-y: auto;
  font: 16px/1.5 "Galmuri11", monospace;
}

p {
  margin: 12px;
  text-align: center;
  word-break: keep-all;
}

.list button {
  gap: 14px;
  padding: 0 16px;
  min-height: 52px;
  background: #fff;
  border: 2px solid #7186b2;
  border-radius: 4px;
  box-shadow: inset 0 -3px #d5dff2;
}

.list button::before {
  content: "";
  width: 10px;
  height: 10px;
  background: #45dc97;
  border: 2px solid #146751;
  box-shadow: inset 0 -2px #18af79;
}

.list .full::before {
  background: #f47272;
  border-color: #962f46;
  box-shadow: none;
}

.list button:enabled:is(:hover, :focus-visible) {
  border-color: #2153da;
  color: #153eaa;
  background: #e8f1ff;
}

.list span:first-child {
  margin-right: auto;
  font: 20px "Galmuri11-Bold", monospace;
}

@media (max-height: 430px) {
  header {
    padding-block: 4px;
  }

  .list {
    gap: 5px;
    padding: 8px 10px 12px;
  }

  .list button {
    min-height: 44px;
  }
}
</style>
