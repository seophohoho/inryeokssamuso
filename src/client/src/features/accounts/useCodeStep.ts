import { computed, onBeforeUnmount, ref } from "vue";
import type { CodeIssued } from "@shared/types/contracts";
import { describeError, emptyError, type ErrorView } from "@/shared/api/errors";

export function useCodeStep(issue: (username: string) => Promise<{ data: CodeIssued }>) {
  const username = ref("");
  const issued = ref<CodeIssued | null>(null);
  const sending = ref(false);
  const error = ref<ErrorView>(emptyError());
  const remaining = ref(0);
  let timer: number | undefined;

  const normalized = computed(() => username.value.trim().replace(/^@/, "").toLowerCase());

  function startCountdown(seconds: number) {
    window.clearInterval(timer);
    remaining.value = seconds;
    timer = window.setInterval(() => {
      remaining.value -= 1;
      if (remaining.value <= 0) window.clearInterval(timer);
    }, 1000);
  }

  async function send() {
    sending.value = true;
    error.value = emptyError();
    try {
      const { data } = await issue(normalized.value);
      issued.value = data;
      startCountdown(data.resend_after);
    } catch (caught) {
      error.value = describeError(caught);
    } finally {
      sending.value = false;
    }
  }

  function reset() {
    window.clearInterval(timer);
    remaining.value = 0;
    issued.value = null;
    error.value = emptyError();
  }

  onBeforeUnmount(() => window.clearInterval(timer));

  return { username, normalized, issued, sending, error, remaining, send, reset };
}
