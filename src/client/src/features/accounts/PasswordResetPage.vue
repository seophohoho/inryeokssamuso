<script setup lang="ts">
import { reactive, ref } from "vue";
import { RouterLink, useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { requestPasswordResetCode, resetPassword } from "./api";
import { useCodeStep } from "./useCodeStep";

const router = useRouter();
const step = useCodeStep((username) => requestPasswordResetCode({ mattermost_username: username }));

const form = reactive({ code: "", newPassword: "", newPasswordConfirm: "" });
const error = ref(emptyError());
const submitting = ref(false);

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
    await router.replace({ path: "/login", query: { reset: "1" } });
  } catch (caught) {
    error.value = describeError(caught);
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <h1>비밀번호 재설정</h1>

  <template v-if="!step.issued.value">
    <p class="muted">가입할 때 쓴 Mattermost 사용자 이름을 입력하면 인증 코드를 DM으로 보냅니다.</p>
    <p v-if="step.error.value.message" class="notice notice-error" role="alert">{{ step.error.value.message }}</p>
    <form class="form" @submit.prevent="step.send()">
      <div class="field">
        <label for="reset-username">Mattermost 사용자 이름</label>
        <input id="reset-username" v-model="step.username.value" type="text" autocomplete="off" placeholder="예: kim_backend" required />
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
        <label for="reset-code">인증 코드</label>
        <input id="reset-code" v-model="form.code" type="text" inputmode="numeric" maxlength="6" autocomplete="one-time-code" required />
        <p v-for="message in error.fields.code" :key="message" class="field-error">{{ message }}</p>
        <button type="button" class="button-quiet" :disabled="step.remaining.value > 0 || step.sending.value" @click="step.send()">
          {{ step.remaining.value > 0 ? `코드 다시 받기 (${step.remaining.value}초)` : "코드 다시 받기" }}
        </button>
      </div>
      <div class="field">
        <label for="reset-password">새 비밀번호</label>
        <input id="reset-password" v-model="form.newPassword" type="password" autocomplete="new-password" required />
        <span class="field-hint">8~128자</span>
        <p v-for="message in error.fields.new_password" :key="message" class="field-error">{{ message }}</p>
      </div>
      <div class="field">
        <label for="reset-password-confirm">새 비밀번호 확인</label>
        <input id="reset-password-confirm" v-model="form.newPasswordConfirm" type="password" autocomplete="new-password" required />
        <p v-for="message in error.fields.new_password_confirm" :key="message" class="field-error">{{ message }}</p>
      </div>
      <button type="submit" class="button" :disabled="submitting">{{ submitting ? "변경 중" : "비밀번호 바꾸기" }}</button>
    </form>
    <div class="links">
      <button type="button" class="button-quiet" @click="back">사용자 이름 다시 입력</button>
    </div>
  </template>

  <div class="links">
    <RouterLink to="/login">로그인으로 돌아가기</RouterLink>
  </div>
</template>
