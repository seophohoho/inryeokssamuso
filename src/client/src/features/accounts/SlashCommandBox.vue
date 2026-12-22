<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useId, useTemplateRef } from "vue";
import type { useCodeStep } from "./useCodeStep";

defineProps<{
  step: ReturnType<typeof useCodeStep>;
}>();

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
      <span class="lp-slash-text">SSAFY Mattermost 16기 공지 팀에서 입력해 주세요</span>
      <span ref="help" class="lp-help">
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
            alt="Mattermost 채팅창에 복사한 명령을 붙여넣고 전송하는 모습"
          />
        </span>
      </span>
    </div>

    <div class="lp-slash-meta">
      <span class="lp-slash-text">남은 시간 {{ step.expiresLabel.value }}</span>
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
