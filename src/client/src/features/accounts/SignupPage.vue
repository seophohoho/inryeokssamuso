<script setup lang="ts">
import { reactive, ref } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { useAuthStore } from "@/shared/auth/store";
import { createAccount, requestSignupCode } from "./api";
import { privacyConsent } from "./privacyConsent";
import { safeRedirect } from "./redirect";
import { useCodeStep } from "./useCodeStep";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const step = useCodeStep((username) => requestSignupCode({ mattermost_username: username }));

const form = reactive({ code: "", loginId: "", password: "", passwordConfirm: "", nickname: "", consent: false });
const error = ref(emptyError());
const submitting = ref(false);

function back() {
  step.reset();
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
      nickname: form.nickname.trim(),
      privacy_consent: true,
    });
    await auth.reload();
    await router.replace(safeRedirect(route.query.redirect));
  } catch (caught) {
    error.value = describeError(caught);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <h1>회원가입</h1>

  <template v-if="!step.issued.value">
    <p class="muted">SSAFY Mattermost 사용자 이름을 입력하면 인증 코드를 DM으로 보냅니다.</p>
    <p v-if="step.error.value.message" class="notice notice-error" role="alert">{{ step.error.value.message }}</p>
    <form class="form" @submit.prevent="step.send()">
      <div class="field">
        <label for="signup-username">Mattermost 사용자 이름</label>
        <input id="signup-username" v-model="step.username.value" type="text" autocomplete="off" placeholder="예: kim_backend" required />
        <p v-for="message in step.error.value.fields.mattermost_username" :key="message" class="field-error">{{ message }}</p>
      </div>
      <button type="submit" class="button" :disabled="step.sending.value">
        {{ step.sending.value ? "보내는 중" : "인증 코드 받기" }}
      </button>
    </form>
  </template>

  <template v-else>
    <p class="notice notice-ok">
      @{{ step.normalized.value }} 님에게 인증 코드를 보냈습니다. {{ Math.round(step.issued.value.expires_in / 60) }}분 안에 입력해 주세요.
    </p>
    <p v-if="error.message" class="notice notice-error" role="alert">{{ error.message }}</p>
    <p v-if="step.error.value.message" class="notice notice-error" role="alert">{{ step.error.value.message }}</p>

    <form class="form" @submit.prevent="submit">
      <div class="field">
        <label for="signup-code">인증 코드</label>
        <input id="signup-code" v-model="form.code" type="text" inputmode="numeric" maxlength="6" autocomplete="one-time-code" required />
        <p v-for="message in error.fields.code" :key="message" class="field-error">{{ message }}</p>
        <button type="button" class="button-quiet" :disabled="step.remaining.value > 0 || step.sending.value" @click="step.send()">
          {{ step.remaining.value > 0 ? `코드 다시 받기 (${step.remaining.value}초)` : "코드 다시 받기" }}
        </button>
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
      <div class="field">
        <label for="signup-nickname">닉네임</label>
        <input id="signup-nickname" v-model="form.nickname" type="text" autocomplete="nickname" required />
        <span class="field-hint">2~30자</span>
        <p v-for="message in error.fields.nickname" :key="message" class="field-error">{{ message }}</p>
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

      <button type="submit" class="button" :disabled="submitting || !form.consent">
        {{ submitting ? "가입 중" : "가입하기" }}
      </button>
    </form>
    <div class="links">
      <button type="button" class="button-quiet" @click="back">사용자 이름 다시 입력</button>
    </div>
  </template>

  <div class="links">
    <RouterLink to="/login">이미 계정이 있나요? 로그인</RouterLink>
  </div>
</template>
