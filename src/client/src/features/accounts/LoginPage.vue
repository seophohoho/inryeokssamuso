<script setup lang="ts">
import { reactive, ref } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";
import { describeError, emptyError } from "@/shared/api/errors";
import { useAuthStore } from "@/shared/auth/store";
import { createSession } from "./api";
import { safeRedirect } from "./redirect";

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();

const form = reactive({ loginId: "", password: "" });
const error = ref(emptyError());
const submitting = ref(false);
const justReset = route.query.reset === "1";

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
  <h1>로그인</h1>
  <p class="muted">SSAFY 교육생 팀 모집 서비스</p>

  <p v-if="justReset" class="notice notice-ok">비밀번호를 바꿨습니다. 새 비밀번호로 로그인해 주세요.</p>
  <p v-if="error.message" class="notice notice-error" role="alert">{{ error.message }}</p>

  <form class="form" @submit.prevent="submit">
    <div class="field">
      <label for="login-id">아이디</label>
      <input id="login-id" v-model="form.loginId" type="text" autocomplete="username" required />
      <p v-for="message in error.fields.login_id" :key="message" class="field-error">{{ message }}</p>
    </div>
    <div class="field">
      <label for="login-password">비밀번호</label>
      <input id="login-password" v-model="form.password" type="password" autocomplete="current-password" required />
      <p v-for="message in error.fields.password" :key="message" class="field-error">{{ message }}</p>
    </div>
    <button type="submit" class="button" :disabled="submitting">{{ submitting ? "로그인 중" : "로그인" }}</button>
  </form>

  <div class="links">
    <RouterLink to="/signup">회원가입</RouterLink>
    <RouterLink to="/password-reset">비밀번호를 잊었나요?</RouterLink>
  </div>
</template>
