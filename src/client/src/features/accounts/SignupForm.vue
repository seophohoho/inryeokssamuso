<script setup lang="ts">
import { computed, nextTick, reactive, ref, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { useAuthStore } from "@/shared/auth/store";
import { choosePhoto, PHOTO_HINT, PhotoError, type Photo } from "@/shared/photo";
import { createAccount, requestSignupCode } from "./api";
import { privacyConsent } from "./privacyConsent";
import SlashCommandBox from "./SlashCommandBox.vue";
import { useCodeStep } from "./useCodeStep";

const VERIFICATION_ERROR_CODES = new Set(["CODE_EXPIRED", "INVALID_VERIFICATION", "VERIFICATION_PENDING"]);

const emit = defineEmits<{
  switchMode: [mode: "login"];
}>();

const router = useRouter();
const auth = useAuthStore();
const issueButton = useTemplateRef<HTMLButtonElement>("issueButton");
const nextButton = useTemplateRef<HTMLButtonElement>("nextButton");
const loginIdInput = useTemplateRef<HTMLInputElement>("loginIdInput");
const step = useCodeStep(() => requestSignupCode());
const stage = ref<"verify" | "account">("verify");
const canProceed = computed(() => step.verified.value && step.expiresRemaining.value > 0);

const form = reactive({
  loginId: "",
  password: "",
  passwordConfirm: "",
  consent: false,
});
const photo = ref<Photo | null>(null);
const photoError = ref("");
const error = ref(emptyError());
const submitting = ref(false);
const registeredToken = ref("");

function focusPrimary() {
  const target = stage.value === "account" ? loginIdInput.value : (issueButton.value ?? nextButton.value);
  target?.focus({ preventScroll: true });
}

defineExpose({ focusPrimary });

function issueCode() {
  error.value = emptyError();
  return step.send();
}

function resetVerification() {
  step.reset();
  error.value = emptyError();
}

async function moveTo(next: "verify" | "account") {
  error.value = emptyError();
  stage.value = next;
  await nextTick();
  focusPrimary();
  window.scrollTo({ top: 0 });
}

async function pickPhoto() {
  try {
    const chosen = await choosePhoto();
    if (!chosen) return;
    photo.value = chosen;
    photoError.value = "";
  } catch (caught) {
    if (!(caught instanceof PhotoError)) throw caught;
    photoError.value = caught.message;
  }
}

function removePhoto() {
  photo.value = null;
  photoError.value = "";
}

async function submit() {
  error.value = emptyError();
  if (!step.issued.value) return;
  if (form.password !== form.passwordConfirm) {
    error.value = { message: "", fields: { password_confirm: ["비밀번호가 서로 다릅니다."] } };
    return;
  }
  submitting.value = true;
  try {
    const token = step.issued.value.verification_token;
    if (registeredToken.value !== token) {
      await createAccount({
        verification_token: token,
        login_id: form.loginId.trim(),
        password: form.password,
        privacy_consent: true,
        photo: photo.value?.data ?? null,
      });
      registeredToken.value = token;
    }
    await auth.reload();
    await router.replace("/");
  } catch (caught) {
    if (caught instanceof ApiRequestError && VERIFICATION_ERROR_CODES.has(caught.body.code)) {
      step.reset();
      await moveTo("verify");
    }
    error.value = describeError(caught);
    if (caught instanceof ApiRequestError && caught.body.code === "INVALID_VERIFICATION") {
      error.value.message = "이미 사용한 인증입니다. 가입이 끝났을 수 있으니 먼저 로그인해 보세요.";
    }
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

    <p v-if="stage === 'verify'" class="landing-mode-note">
      코드를 발급한 뒤 SSAFY Mattermost에서 인증 명령을 입력해 본인 계정을 확인합니다.
    </p>
    <p v-else class="landing-mode-note">@{{ step.verifiedUsername.value }} 계정으로 가입합니다.</p>

    <p v-if="error.message" class="lp-notice lp-notice-error" role="alert">
      {{ error.message }}
    </p>
    <p v-if="step.error.value.message" class="lp-notice lp-notice-error" role="alert">
      {{ step.error.value.message }}
    </p>

    <div v-if="stage === 'verify'" class="lp-form lp-form-compact">
      <img
        src="/landing/mattermost_guide.gif"
        width="740"
        height="370"
        alt="Mattermost에서 16기 공지 팀을 고르고 채팅창에 복사한 명령을 붙여넣는 모습"
        class="lp-guide"
      />

      <div class="lp-field">
        <span class="lp-label">Mattermost 본인 인증</span>

        <button
          v-if="!step.issued.value"
          ref="issueButton"
          type="button"
          class="lp-btn-secondary lp-btn-full"
          :disabled="step.sending.value"
          @click="issueCode"
        >
          {{ step.sending.value ? "발급하는 중..." : "인증 코드 발급" }}
        </button>

        <div v-else-if="canProceed" class="lp-slash-box lp-slash-box-ok" role="status">
          <div class="lp-slash-head">
            <span class="lp-slash-account">@{{ step.verifiedUsername.value }} 인증 완료</span>
            <button type="button" class="lp-btn-secondary" @click="resetVerification">
              다른 계정
            </button>
          </div>
          <span class="lp-slash-text">
            남은 시간 <strong>{{ step.expiresLabel.value }}</strong> 안에 가입을 마무리해 주세요.
          </span>
        </div>

        <div
          v-else-if="step.expired.value || step.verified.value"
          class="lp-slash-box lp-slash-box-error"
          role="alert"
        >
          <span class="lp-slash-text">인증 코드가 만료되었습니다. 새 코드를 발급받아 주세요.</span>
          <button
            type="button"
            class="lp-btn-secondary lp-btn-full"
            :disabled="step.sending.value"
            @click="issueCode"
          >
            {{ step.sending.value ? "발급하는 중..." : "새 코드 발급" }}
          </button>
        </div>

        <SlashCommandBox v-else :step="step" :show-guide="false" @reissue="issueCode" />
      </div>

      <button
        ref="nextButton"
        type="button"
        class="lp-btn lp-btn-full"
        :disabled="!canProceed"
        @click="moveTo('account')"
      >
        다음
      </button>
    </div>

    <form v-else class="lp-form lp-form-compact" @submit.prevent="submit">
      <div class="lp-field">
        <label for="landing-signup-login-id" class="lp-label">아이디</label>
        <input
          id="landing-signup-login-id"
          ref="loginIdInput"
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

      <div class="lp-field" role="group" aria-labelledby="landing-signup-photo">
        <span id="landing-signup-photo" class="lp-label">프로필 사진 (선택)</span>
        <div class="lp-photo">
          <img v-if="photo" :src="photo.preview" alt="고른 프로필 사진" class="lp-photo-face" />
          <span v-else class="lp-photo-face" aria-hidden="true">?</span>
          <button type="button" class="lp-btn-secondary" @click="pickPhoto">
            {{ photo ? "바꾸기" : "사진 고르기" }}
          </button>
          <button v-if="photo" type="button" class="lp-btn-secondary" @click="removePhoto">지우기</button>
        </div>
        <span class="lp-hint">{{ PHOTO_HINT }}</span>
        <p v-if="photoError" class="lp-field-error" role="alert">{{ photoError }}</p>
        <p v-for="message in error.fields.photo" :key="message" class="lp-field-error">
          {{ message }}
        </p>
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
        :disabled="submitting || !form.consent"
      >
        {{ submitting ? "가입하는 중..." : "가입하기" }}
      </button>
    </form>

    <div class="lp-frame-links">
      <button v-if="stage === 'verify'" type="button" class="lp-link-btn" @click="emit('switchMode', 'login')">
        이미 계정이 있나요? 로그인
      </button>
      <button v-else type="button" class="lp-link-btn" :disabled="submitting" @click="moveTo('verify')">
        이전 단계로
      </button>
    </div>
  </div>
</template>
