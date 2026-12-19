<script setup lang="ts">
import { reactive, ref, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { useAuthStore } from "@/shared/auth/store";
import { createAccount, requestSignupCode } from "./api";
import { privacyConsent } from "./privacyConsent";
import { useCodeStep } from "./useCodeStep";

const emit = defineEmits<{
  switchMode: [mode: "login"];
}>();

const router = useRouter();
const auth = useAuthStore();
const usernameInput = useTemplateRef<HTMLInputElement>("usernameInput");
const step = useCodeStep((username) => requestSignupCode({ mattermost_username: username }));

const form = reactive({
  code: "",
  loginId: "",
  password: "",
  passwordConfirm: "",
  consent: false,
});
const error = ref(emptyError());
const submitting = ref(false);

function focusPrimary() {
  usernameInput.value?.focus({ preventScroll: true });
}

defineExpose({ focusPrimary });

function sendCode() {
  error.value = emptyError();
  return step.send();
}

function sendFromUsername() {
  if (step.sending.value || !step.normalized.value) return;
  return sendCode();
}

function editUsername() {
  step.reset();
  form.code = "";
  error.value = emptyError();
}

async function submit() {
  error.value = emptyError();
  if (form.password !== form.passwordConfirm) {
    error.value = { message: "", fields: { password_confirm: ["비밀번호가 서로 다릅니다."] } };
    return;
  }
  submitting.value = true;
  try {
    await createAccount({
      mattermost_username: step.normalized.value,
      code: form.code.trim(),
      login_id: form.loginId.trim(),
      password: form.password,
      privacy_consent: true,
    });
    await auth.reload();
    await router.replace("/");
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
      <h2 class="landing-mode-title">회원가입</h2>
      <button type="button" class="lp-link-btn" @click="emit('switchMode', 'login')">
        로그인으로 돌아가기
      </button>
    </div>

    <p class="landing-mode-note">
      SSAFY Mattermost 사용자 이름을 입력하면 인증 코드를 DM으로 보냅니다.
    </p>

    <p v-if="error.message" class="lp-notice lp-notice-error" role="alert">
      {{ error.message }}
    </p>
    <p v-if="step.error.value.message" class="lp-notice lp-notice-error" role="alert">
      {{ step.error.value.message }}
    </p>

    <form class="lp-form lp-form-compact" @submit.prevent="submit">
      <div class="lp-field">
        <label for="landing-signup-username" class="lp-label">Mattermost 사용자 이름</label>
        <div class="lp-row">
          <input
            id="landing-signup-username"
            ref="usernameInput"
            v-model="step.username.value"
            type="text"
            autocomplete="off"
            placeholder="예: kim_backend"
            class="lp-input"
            required
            :disabled="!!step.issued.value"
            @keydown.enter.prevent="sendFromUsername"
          />
          <button
            v-if="!step.issued.value"
            type="button"
            class="lp-btn-secondary"
            :disabled="step.sending.value || !step.normalized.value"
            @click="sendCode"
          >
            {{ step.sending.value ? "보내는 중" : "인증 코드 받기" }}
          </button>
          <button v-else type="button" class="lp-btn-secondary" @click="editUsername">
            이름 수정
          </button>
        </div>
        <p v-for="message in step.error.value.fields.mattermost_username" :key="message" class="lp-field-error">
          {{ message }}
        </p>
      </div>

      <p v-if="step.issued.value" class="lp-notice lp-notice-ok" role="status">
        @{{ step.normalized.value }} 님에게 인증 코드를 보냈습니다. {{ Math.round(step.issued.value.expires_in / 60) }}분 안에 입력해 주세요.
      </p>

      <div class="lp-field">
        <label for="landing-signup-code" class="lp-label">인증 코드</label>
        <div class="lp-row">
          <input
            id="landing-signup-code"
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
            v-if="step.issued.value"
            type="button"
            class="lp-btn-secondary"
            :disabled="step.remaining.value > 0 || step.sending.value"
            @click="sendCode"
          >
            {{ step.remaining.value > 0 ? `다시 받기 (${step.remaining.value}초)` : "다시 받기" }}
          </button>
        </div>
        <span v-if="!step.issued.value" class="lp-hint">먼저 '인증 코드 받기'를 눌러 주세요.</span>
        <p v-for="message in error.fields.code" :key="message" class="lp-field-error">
          {{ message }}
        </p>
      </div>

      <div class="lp-field">
        <label for="landing-signup-login-id" class="lp-label">아이디</label>
        <input
          id="landing-signup-login-id"
          v-model="form.loginId"
          type="text"
          autocomplete="username"
          placeholder="영문, 숫자, _ 로 4~50자"
          class="lp-input"
          required
        />
        <p v-for="message in error.fields.login_id" :key="message" class="lp-field-error">
          {{ message }}
        </p>
      </div>

      <div class="lp-grid-2">
        <div class="lp-field">
          <label for="landing-signup-pw" class="lp-label">비밀번호</label>
          <input
            id="landing-signup-pw"
            v-model="form.password"
            type="password"
            autocomplete="new-password"
            placeholder="8~128자"
            class="lp-input"
            required
          />
          <p v-for="message in error.fields.password" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>

        <div class="lp-field">
          <label for="landing-signup-pw-confirm" class="lp-label">비밀번호 확인</label>
          <input
            id="landing-signup-pw-confirm"
            v-model="form.passwordConfirm"
            type="password"
            autocomplete="new-password"
            placeholder="다시 입력"
            class="lp-input"
            required
          />
          <p v-for="message in error.fields.password_confirm" :key="message" class="lp-field-error">
            {{ message }}
          </p>
        </div>
      </div>

      <details class="lp-consent-details">
        <summary class="lp-consent-summary">개인정보 수집·이용 안내 보기</summary>
        <div class="lp-consent" tabindex="0" aria-label="개인정보 수집·이용 안내">
          <section v-for="section in privacyConsent.sections" :key="section.heading">
            <h3>{{ section.heading }}</h3>
            <ul>
              <li v-for="item in section.items" :key="item">{{ item }}</li>
            </ul>
          </section>
          <p>{{ privacyConsent.refusal }}</p>
        </div>
      </details>

      <label class="lp-check">
        <input v-model="form.consent" type="checkbox" />
        <span>{{ privacyConsent.label }}</span>
      </label>
      <p v-for="message in error.fields.privacy_consent" :key="message" class="lp-field-error">
        {{ message }}
      </p>

      <button
        type="submit"
        class="lp-btn lp-btn-full"
        :disabled="submitting || !form.consent || !step.issued.value"
      >
        {{ submitting ? "가입하는 중..." : "가입하기" }}
      </button>
    </form>

    <div class="lp-frame-links">
      <button type="button" class="lp-link-btn" @click="emit('switchMode', 'login')">
        이미 계정이 있나요? 로그인
      </button>
    </div>
  </div>
</template>
