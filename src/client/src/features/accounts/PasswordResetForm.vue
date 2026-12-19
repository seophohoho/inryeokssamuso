<script setup lang="ts">
import { reactive, ref, useTemplateRef } from "vue";
import { describeError, emptyError } from "@/shared/api/errors";
import { requestPasswordResetCode, resetPassword } from "./api";
import { useCodeStep } from "./useCodeStep";

const emit = defineEmits<{
  switchMode: [mode: "login"];
  resetDone: [];
}>();

const usernameInput = useTemplateRef<HTMLInputElement>("usernameInput");
const step = useCodeStep((username) => requestPasswordResetCode({ mattermost_username: username }));

const form = reactive({ code: "", newPassword: "", newPasswordConfirm: "" });
const error = ref(emptyError());
const submitting = ref(false);

function focusPrimary() {
  usernameInput.value?.focus({ preventScroll: true });
}

defineExpose({ focusPrimary });

function back() {
  step.reset();
  error.value = emptyError();
}

async function submit() {
  error.value = emptyError();
  if (form.newPassword !== form.newPasswordConfirm) {
    error.value = { message: "", fields: { new_password_confirm: ["비밀번호가 서로 다릅니다."] } };
    return;
  }
  submitting.value = true;
  try {
    await resetPassword({
      mattermost_username: step.normalized.value,
      code: form.code.trim(),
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

    <template v-if="!step.issued.value">
      <p class="landing-mode-note">
        가입할 때 쓴 Mattermost 사용자 이름을 입력하면 인증 코드를 DM으로 보냅니다.
      </p>
      <p v-if="step.error.value.message" class="lp-notice lp-notice-error" role="alert">
        {{ step.error.value.message }}
      </p>
      <form class="lp-form" @submit.prevent="step.send()">
        <div class="lp-field">
          <label for="landing-reset-username" class="lp-label">Mattermost 사용자 이름</label>
          <input
            id="landing-reset-username"
            ref="usernameInput"
            v-model="step.username.value"
            type="text"
            autocomplete="off"
            placeholder="예: kim_backend"
            class="lp-input"
            required
          />
          <p v-for="message in step.error.value.fields.mattermost_username" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>
        <button type="submit" class="lp-btn lp-btn-full" :disabled="step.sending.value || !step.normalized.value">
          {{ step.sending.value ? "보내는 중..." : "인증 코드 받기" }}
        </button>
      </form>
    </template>

    <template v-else>
      <p class="lp-notice lp-notice-ok" role="status">
        @{{ step.normalized.value }} 님에게 인증 코드를 보냈습니다. {{ Math.round(step.issued.value.expires_in / 60) }}분 안에 입력해 주세요.
      </p>
      <p v-if="error.message" class="lp-notice lp-notice-error" role="alert">
        {{ error.message }}
      </p>
      <p v-if="step.error.value.message" class="lp-notice lp-notice-error" role="alert">
        {{ step.error.value.message }}
      </p>

      <form class="lp-form" @submit.prevent="submit">
        <div class="lp-field">
          <label for="landing-reset-code" class="lp-label">인증 코드</label>
          <div class="lp-row">
            <input
              id="landing-reset-code"
              v-model="form.code"
              type="text"
              inputmode="numeric"
              maxlength="6"
              autocomplete="one-time-code"
              placeholder="6자리 코드"
              class="lp-input"
              required
            />
            <button
              type="button"
              class="lp-btn-secondary"
              :disabled="step.remaining.value > 0 || step.sending.value"
              @click="step.send()"
            >
              {{ step.remaining.value > 0 ? `다시 받기 (${step.remaining.value}초)` : "다시 받기" }}
            </button>
          </div>
          <p v-for="message in error.fields.code" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>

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
          사용자 이름 다시 입력
        </button>
      </div>
    </template>
  </div>
</template>
