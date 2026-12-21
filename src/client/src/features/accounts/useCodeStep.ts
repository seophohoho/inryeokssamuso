import { computed, onBeforeUnmount, ref } from "vue";
import type { CodeIssued, VerificationStatusValue } from "@shared/types/contracts";
import { describeError, emptyError, type ErrorView } from "@/shared/api/errors";
import { fetchVerificationStatus } from "./api";

const POLL_INTERVAL_MS = 2000;

export function useCodeStep(issue: () => Promise<{ data: CodeIssued }>) {
  const issued = ref<CodeIssued | null>(null);
  const status = ref<VerificationStatusValue | null>(null);
  const verifiedUsername = ref<string | null>(null);
  const sending = ref(false);
  const error = ref<ErrorView>(emptyError());
  const resendRemaining = ref(0);
  const expiresRemaining = ref(0);
  const copied = ref(false);

  let countdownTimer: number | undefined;
  let pollTimer: number | undefined;
  let copyTimer: number | undefined;
  let generation = 0;

  const slashText = computed(() => (issued.value ? `${issued.value.command} ${issued.value.code}` : ""));
  const verified = computed(() => status.value === "VERIFIED" && !!verifiedUsername.value);
  const expired = computed(
    () => status.value === "EXPIRED" || (status.value === "PENDING" && expiresRemaining.value <= 0),
  );
  const expiresLabel = computed(() => {
    const total = Math.max(0, expiresRemaining.value);
    const minutes = Math.floor(total / 60);
    const seconds = String(total % 60).padStart(2, "0");
    return `${minutes}:${seconds}`;
  });

  function stopPolling() {
    window.clearInterval(pollTimer);
    pollTimer = undefined;
  }

  function stopTimers() {
    window.clearInterval(countdownTimer);
    countdownTimer = undefined;
    stopPolling();
    window.clearTimeout(copyTimer);
    copyTimer = undefined;
  }

  function startCountdown() {
    window.clearInterval(countdownTimer);
    countdownTimer = window.setInterval(() => {
      if (resendRemaining.value > 0) resendRemaining.value -= 1;
      if (expiresRemaining.value > 0) {
        expiresRemaining.value -= 1;
        if (expiresRemaining.value === 0 && status.value === "PENDING") {
          status.value = "EXPIRED";
          stopPolling();
        }
      }
      if (resendRemaining.value <= 0 && expiresRemaining.value <= 0) {
        window.clearInterval(countdownTimer);
        countdownTimer = undefined;
      }
    }, 1000);
  }

  async function pollOnce(runId: number, token: string) {
    try {
      const { data } = await fetchVerificationStatus({ verification_token: token });
      if (runId !== generation) return;
      status.value = data.status;
      verifiedUsername.value = data.mattermost_username;
      expiresRemaining.value = data.expires_in;
      if (data.status !== "PENDING") stopPolling();
    } catch (caught) {
      if (runId !== generation) return;
      error.value = describeError(caught);
      stopPolling();
    }
  }

  function startPolling(runId: number, token: string) {
    stopPolling();
    pollTimer = window.setInterval(() => {
      void pollOnce(runId, token);
    }, POLL_INTERVAL_MS);
  }

  async function send() {
    generation += 1;
    const runId = generation;
    stopTimers();
    sending.value = true;
    error.value = emptyError();
    copied.value = false;
    try {
      const { data } = await issue();
      if (runId !== generation) return;
      issued.value = data;
      status.value = "PENDING";
      verifiedUsername.value = null;
      resendRemaining.value = data.resend_after;
      expiresRemaining.value = data.expires_in;
      startCountdown();
      startPolling(runId, data.verification_token);
    } catch (caught) {
      if (runId !== generation) return;
      error.value = describeError(caught);
    } finally {
      if (runId === generation) sending.value = false;
    }
  }

  async function copyCommand() {
    if (!slashText.value) return;
    try {
      await navigator.clipboard.writeText(slashText.value);
      copied.value = true;
      window.clearTimeout(copyTimer);
      copyTimer = window.setTimeout(() => {
        copied.value = false;
      }, 2000);
    } catch {
      copied.value = false;
    }
  }

  function reset() {
    generation += 1;
    stopTimers();
    issued.value = null;
    status.value = null;
    verifiedUsername.value = null;
    resendRemaining.value = 0;
    expiresRemaining.value = 0;
    copied.value = false;
    error.value = emptyError();
  }

  onBeforeUnmount(() => {
    generation += 1;
    stopTimers();
  });

  return {
    issued,
    status,
    verifiedUsername,
    verified,
    expired,
    slashText,
    sending,
    error,
    resendRemaining,
    expiresRemaining,
    expiresLabel,
    copied,
    send,
    copyCommand,
    reset,
  };
}
