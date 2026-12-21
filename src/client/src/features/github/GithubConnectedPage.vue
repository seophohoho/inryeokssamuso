<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { describeError } from "@/shared/api/errors";
import { finishGithubAuthorization } from "./api";
import { GITHUB_AUTH_MESSAGE, type GithubAuthMessage } from "./message";

const route = useRoute();
const result = ref("GitHub 계정을 확인하는 중입니다.");

async function verify() {
  const { code, state } = route.query;
  if (typeof code !== "string" || typeof state !== "string") return "GitHub 인증을 취소했습니다.";
  try {
    await finishGithubAuthorization({ code, state });
    return null;
  } catch (error) {
    return describeError(error).message;
  }
}

onMounted(async () => {
  const failure = await verify();
  result.value = `${failure ?? "GitHub 계정을 확인했습니다."} 이 창을 닫아 주세요.`;
  if (!window.opener) return;
  window.opener.postMessage({ type: GITHUB_AUTH_MESSAGE, failure } satisfies GithubAuthMessage, location.origin);
  window.close();
});
</script>

<template>
  <section>
    <h1>GitHub 인증</h1>
    <p>{{ result }}</p>
  </section>
</template>
