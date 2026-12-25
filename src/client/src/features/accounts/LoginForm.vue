<script setup lang="ts">
import { reactive, ref, useTemplateRef } from "vue";
import { useRoute, useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { useAuthStore } from "@/shared/auth/store";
import { createSession } from "./api";
import { safeRedirect } from "./redirect";

defineProps<{
  resetNotice: boolean;
}>();

const emit = defineEmits<{
  switchMode: [mode: "signup" | "reset"];
}>();

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const loginIdInput = useTemplateRef<HTMLInputElement>("loginIdInput");

const form = reactive({ loginId: "", password: "" });
const error = ref(emptyError());
const submitting = ref(false);

function focusPrimary() {
  loginIdInput.value?.focus({ preventScroll: true });
}

defineExpose({ focusPrimary });

async function submit() {
  submitting.value = true;
  error.value = emptyError();
  try {
    await createSession({ login_id: form.loginId.trim(), password: form.password });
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
  <div>
    <p v-if="resetNotice" class="lp-notice lp-notice-ok" role="status">
      비밀번호를 바꿨습니다. 새 비밀번호로 로그인해 주세요.
    </p>
    <p v-else-if="auth.replaced" class="lp-notice" role="status">
      다른 탭이나 기기에서 접속해 이 화면은 로그아웃되었습니다. 직접 접속한 것이 아니라면 비밀번호를 재설정해 주세요.
    </p>
    <p v-if="error.message" class="lp-notice lp-notice-error" role="alert">
      {{ error.message }}
    </p>

    <form class="lp-form" @submit.prevent="submit">
      <div class="lp-field">
        <label for="landing-login-id" class="lp-label">아이디</label>
        <input
          id="landing-login-id"
          ref="loginIdInput"
          v-model="form.loginId"
          type="text"
          autocomplete="username"
          placeholder="아이디 입력"
          class="lp-input"
          required
        />
        <p v-for="message in error.fields.login_id" :key="message" class="lp-field-error">
          {{ message }}
        </p>
      </div>

      <div class="lp-field">
        <label for="landing-login-pw" class="lp-label">비밀번호</label>
        <input
          id="landing-login-pw"
          v-model="form.password"
          type="password"
          autocomplete="current-password"
          placeholder="비밀번호 입력"
          class="lp-input"
          required
        />
        <p v-for="message in error.fields.password" :key="message" class="lp-field-error">
          {{ message }}
        </p>
      </div>

      <button type="submit" class="lp-btn lp-btn-full" :disabled="submitting">
        {{ submitting ? "입장하는 중..." : "로그인" }}
      </button>
    </form>

    <div class="lp-frame-links">
      <button type="button" class="lp-link-btn" @click="emit('switchMode', 'signup')">
        회원가입
      </button>
      <button type="button" class="lp-link-btn" @click="emit('switchMode', 'reset')">
        비밀번호 재설정
      </button>
    </div>
  </div>
</template>
