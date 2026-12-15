<script setup lang="ts">
import { reactive, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { useAuthStore } from "@/shared/auth/store";
import { createAccount, requestSignupCode } from "./api";
import { privacyConsent } from "./privacyConsent";
import { useCodeStep } from "./useCodeStep";

const router = useRouter();
const auth = useAuthStore();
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
    await router.replace("/onboarding");
  } catch (caught) {
    error.value = describeError(caught);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <h1>회원가입</h1>
  <p class="muted">SSAFY Mattermost 사용자 이름을 입력하면 인증 코드를 DM으로 보냅니다.</p>
  <p v-if="error.message" class="notice notice-error" role="alert">{{ error.message }}</p>
  <p v-if="step.error.value.message" class="notice notice-error" role="alert">{{ step.error.value.message }}</p>

  <form class="form" @submit.prevent="submit">
    <div class="field">
      <label for="signup-username">Mattermost 사용자 이름</label>
      <div class="field-row">
        <input
          id="signup-username"
          v-model="step.username.value"
          type="text"
          autocomplete="off"
          placeholder="예: kim_backend"
          required
          :disabled="!!step.issued.value"
          @keydown.enter.prevent="sendFromUsername"
        />
        <button
          v-if="!step.issued.value"
          type="button"
          class="button-quiet"
          :disabled="step.sending.value || !step.normalized.value"
          @click="sendCode"
        >
          {{ step.sending.value ? "보내는 중" : "인증 코드 받기" }}
        </button>
        <button v-else type="button" class="button-quiet" @click="editUsername">이름 수정</button>
      </div>
      <p v-for="message in step.error.value.fields.mattermost_username" :key="message" class="field-error">{{ message }}</p>
    </div>

    <p v-if="step.issued.value" class="notice notice-ok">
      @{{ step.normalized.value }} 님에게 인증 코드를 보냈습니다. {{ Math.round(step.issued.value.expires_in / 60) }}분 안에 입력해 주세요.
    </p>

    <div class="field">
      <label for="signup-code">인증 코드</label>
      <div class="field-row">
        <input id="signup-code" v-model="form.code" type="text" inputmode="numeric" maxlength="6" autocomplete="one-time-code" required />
        <button
          v-if="step.issued.value"
          type="button"
          class="button-quiet"
          :disabled="step.remaining.value > 0 || step.sending.value"
          @click="sendCode"
        >
          {{ step.remaining.value > 0 ? `코드 다시 받기 (${step.remaining.value}초)` : "코드 다시 받기" }}
        </button>
      </div>
      <span v-if="!step.issued.value" class="field-hint">먼저 '인증 코드 받기'를 눌러 주세요.</span>
      <p v-for="message in error.fields.code" :key="message" class="field-error">{{ message }}</p>
    </div>

    <div class="field">
      <label for="signup-login-id">아이디</label>
      <input id="signup-login-id" v-model="form.loginId" type="text" autocomplete="username" required />
      <span class="field-hint">영문, 숫자, _ 로 4~50자</span>
      <p v-for="message in error.fields.login_id" :key="message" class="field-error">{{ message }}</p>
    </div>
    <div class="field">
      <label for="signup-password">비밀번호</label>
      <input id="signup-password" v-model="form.password" type="password" autocomplete="new-password" required />
      <span class="field-hint">8~128자</span>
      <p v-for="message in error.fields.password" :key="message" class="field-error">{{ message }}</p>
    </div>
    <div class="field">
      <label for="signup-password-confirm">비밀번호 확인</label>
      <input id="signup-password-confirm" v-model="form.passwordConfirm" type="password" autocomplete="new-password" required />
      <p v-for="message in error.fields.password_confirm" :key="message" class="field-error">{{ message }}</p>
    </div>
    <div class="consent-box" tabindex="0" aria-label="개인정보 수집·이용 안내">
      <section v-for="section in privacyConsent.sections" :key="section.heading">
        <h3>{{ section.heading }}</h3>
        <ul>
          <li v-for="item in section.items" :key="item">{{ item }}</li>
        </ul>
      </section>
      <p class="muted">{{ privacyConsent.refusal }}</p>
    </div>
    <label class="check">
      <input v-model="form.consent" type="checkbox" />
      {{ privacyConsent.label }}
    </label>
    <p v-for="message in error.fields.privacy_consent" :key="message" class="field-error">{{ message }}</p>

    <button type="submit" class="button" :disabled="submitting || !form.consent || !step.issued.value">
      {{ submitting ? "가입 중" : "가입하기" }}
    </button>
  </form>

  <div class="links">
    <RouterLink to="/login">이미 계정이 있나요? 로그인</RouterLink>
  </div>
</template>
