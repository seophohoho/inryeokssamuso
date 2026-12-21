<script setup lang="ts">
import { reactive, ref, useTemplateRef } from "vue";
import { describeError, emptyError } from "@/shared/api/errors";
import { requestPasswordResetCode, resetPassword } from "./api";
import { useCodeStep } from "./useCodeStep";

const emit = defineEmits<{
  switchMode: [mode: "login"];
  resetDone: [];
}>();

const issueButton = useTemplateRef<HTMLButtonElement>("issueButton");
const step = useCodeStep(() => requestPasswordResetCode());

const form = reactive({ newPassword: "", newPasswordConfirm: "" });
const error = ref(emptyError());
const submitting = ref(false);

function focusPrimary() {
  issueButton.value?.focus({ preventScroll: true });
}

defineExpose({ focusPrimary });

function issueCode() {
  error.value = emptyError();
  return step.send();
}

function back() {
  step.reset();
  form.newPassword = "";
  form.newPasswordConfirm = "";
  error.value = emptyError();
}

async function submit() {
  error.value = emptyError();
  if (!step.issued.value || !step.verified.value) {
    error.value = { message: "먼저 Mattermost 인증을 완료해 주세요.", fields: {} };
    return;
  }
  if (form.newPassword !== form.newPasswordConfirm) {
    error.value = { message: "", fields: { new_password_confirm: ["비밀번호가 서로 다릅니다."] } };
    return;
  }
  submitting.value = true;
  try {
    await resetPassword({
      verification_token: step.issued.value.verification_token,
      new_password: form.newPassword,
    });
    emit("resetDone");
  } catch (caught) {
    error.value = describeError(caught);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div>
    <div class="landing-mode-bar">
      <h2 class="landing-mode-title">비밀번호 재설정</h2>
      <button type="button" class="lp-link-btn" @click="emit('switchMode', 'login')">
        로그인으로 돌아가기
      </button>
    </div>

    <template v-if="!step.verified.value">
      <p class="landing-mode-note">
        코드를 발급한 뒤 SSAFY Mattermost에서 인증 명령을 입력해 본인 계정을 확인합니다.
      </p>
      <p v-if="step.error.value.message" class="lp-notice lp-notice-error" role="alert">
        {{ step.error.value.message }}
      </p>

      <div v-if="!step.issued.value" class="lp-form">
        <button
          ref="issueButton"
          type="button"
          class="lp-btn lp-btn-full"
          :disabled="step.sending.value"
          @click="issueCode"
        >
          {{ step.sending.value ? "발급하는 중..." : "인증 코드 발급" }}
        </button>
      </div>

      <div v-else-if="step.expired.value" class="lp-slash-box lp-slash-box-error" role="alert">
        <span class="lp-hint">인증 코드가 만료되었습니다. 새 코드를 발급받아 주세요.</span>
        <button
          type="button"
          class="lp-btn-secondary lp-btn-full"
          :disabled="step.sending.value"
          @click="issueCode"
        >
          {{ step.sending.value ? "발급하는 중..." : "새 코드 발급" }}
        </button>
      </div>

      <div v-else class="lp-slash-box" role="status">
        <div class="lp-row">
          <code class="lp-slash-command">{{ step.slashText.value }}</code>
          <button type="button" class="lp-btn-secondary" @click="step.copyCommand()">
            {{ step.copied.value ? "복사됨" : "복사" }}
          </button>
        </div>
        <div class="lp-slash-meta">
          <span class="lp-hint">
            SSAFY Mattermost 아무 채팅창에 입력해 주세요 · 남은 시간 {{ step.expiresLabel.value }}
          </span>
          <button
            type="button"
            class="lp-link-btn lp-link-btn-sm"
            :disabled="step.resendRemaining.value > 0 || step.sending.value"
            @click="issueCode"
          >
            {{ step.resendRemaining.value > 0 ? `새 코드 (${step.resendRemaining.value}초)` : "새 코드 발급" }}
          </button>
        </div>
      </div>
    </template>

    <template v-else>
      <p class="lp-notice lp-notice-ok" role="status">
        @{{ step.verifiedUsername.value }} 계정이 인증되었습니다. {{ step.expiresLabel.value }} 안에 새 비밀번호를 입력해 주세요.
      </p>
      <p v-if="error.message" class="lp-notice lp-notice-error" role="alert">
        {{ error.message }}
      </p>

      <form class="lp-form" @submit.prevent="submit">
        <div class="lp-field">
          <label for="landing-reset-pw" class="lp-label">새 비밀번호</label>
          <input
            id="landing-reset-pw"
            v-model="form.newPassword"
            type="password"
            autocomplete="new-password"
            placeholder="8~128자"
            class="lp-input"
            required
          />
          <p v-for="message in error.fields.new_password" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>

        <div class="lp-field">
          <label for="landing-reset-pw-confirm" class="lp-label">새 비밀번호 확인</label>
          <input
            id="landing-reset-pw-confirm"
            v-model="form.newPasswordConfirm"
            type="password"
            autocomplete="new-password"
            placeholder="새 비밀번호 다시 입력"
            class="lp-input"
            required
          />
          <p v-for="message in error.fields.new_password_confirm" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>

        <button type="submit" class="lp-btn lp-btn-full" :disabled="submitting">
          {{ submitting ? "변경하는 중..." : "비밀번호 바꾸기" }}
        </button>
      </form>

      <div class="lp-frame-links">
        <button type="button" class="lp-link-btn" @click="back">
          다른 계정으로 인증
        </button>
      </div>
    </template>
  </div>
</template>
