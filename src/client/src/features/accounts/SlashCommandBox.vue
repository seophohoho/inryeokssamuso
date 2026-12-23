<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, useTemplateRef } from "vue";
import type { useCodeStep } from "./useCodeStep";

withDefaults(
  defineProps<{
    step: ReturnType<typeof useCodeStep>;
    showGuide?: boolean;
  }>(),
  { showGuide: true },
);

const emit = defineEmits<{
  reissue: [];
}>();

const guideId = useId();
const help = useTemplateRef<HTMLElement>("help");
const hovered = ref(false);
const pinned = ref(false);
const guideOpen = computed(() => hovered.value || pinned.value);

function onPointerEnter(event: PointerEvent) {
  if (event.pointerType === "mouse") hovered.value = true;
}

function onPointerLeave(event: PointerEvent) {
  if (event.pointerType === "mouse") closeGuide();
}

function closeGuide() {
  hovered.value = false;
  pinned.value = false;
}

function onOutsidePointerDown(event: PointerEvent) {
  if (!help.value?.contains(event.target as Node)) closeGuide();
}

onMounted(() => document.addEventListener("pointerdown", onOutsidePointerDown));
onBeforeUnmount(() => document.removeEventListener("pointerdown", onOutsidePointerDown));
</script>

<template>
  <div class="lp-slash-box" role="status">
    <div class="lp-row">
      <code class="lp-slash-command">{{ step.slashText.value }}</code>
      <button type="button" class="lp-btn-secondary" @click="step.copyCommand()">
        {{ step.copied.value ? "복사됨" : "복사" }}
      </button>
    </div>

    <div class="lp-slash-guide" @keydown.esc="closeGuide">
      <p class="lp-slash-text lp-slash-steps">
        <span>
          SSAFY Mattermost
          <img src="/landing/mattermost_team.png" width="46" height="46" alt="16기 공지" class="lp-team-icon" />
          팀의 <strong>아무 채팅창</strong>에
        </span>
        <span>위 코드 <strong>복사+<wbr />붙여넣기+<wbr />엔터키</strong>를 눌러주세요</span>
        <span class="lp-slash-safe">안심하세요, 입력값은 본인만 보입니다</span>
      </p>
      <span v-if="showGuide" ref="help" class="lp-help">
        <button
          type="button"
          class="lp-help-btn"
          aria-label="Mattermost 입력 방법 보기"
          :aria-expanded="guideOpen"
          :aria-controls="guideId"
          @pointerenter="onPointerEnter"
          @pointerleave="onPointerLeave"
          @click="pinned = !pinned"
          @blur="pinned = false"
        >
          ?
        </button>
        <span :id="guideId" class="lp-help-pop" :class="{ 'lp-help-pop-open': guideOpen }">
          <img
            src="/landing/mattermost_guide.gif"
            alt="Mattermost에서 16기 공지 팀을 고르고 채팅창에 복사한 명령을 붙여넣는 모습"
          />
        </span>
      </span>
    </div>

    <div class="lp-slash-meta">
      <span class="lp-slash-text">남은 시간 <strong>{{ step.expiresLabel.value }}</strong></span>
      <button
        type="button"
        class="lp-link-btn"
        :disabled="step.resendRemaining.value > 0 || step.sending.value"
        @click="emit('reissue')"
      >
        {{ step.resendRemaining.value > 0 ? `새 코드 (${step.resendRemaining.value}초)` : "새 코드 발급" }}
      </button>
    </div>
  </div>
</template>
