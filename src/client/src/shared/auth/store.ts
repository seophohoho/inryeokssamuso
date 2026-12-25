import { computed, ref } from "vue";
import { defineStore } from "pinia";
import type { Me } from "@shared/types/contracts";
import { ApiRequestError } from "@/shared/api/request";
import { deleteSession, fetchMe } from "./api";

export const useAuthStore = defineStore("auth", () => {
  const me = ref<Me | null>(null);
  const loaded = ref(false);
  const replaced = ref(false);
  const loggedIn = computed(() => me.value !== null);
  let pending: Promise<void> | null = null;
  let ended = 0;

  function setMe(value: Me | null) {
    me.value = value;
    loaded.value = true;
    if (value) replaced.value = false;
  }

  function clear() {
    ended++;
    setMe(null);
  }

  function endReplaced() {
    clear();
    replaced.value = true;
  }

  async function reload() {
    const before = ended;
    const { data } = await fetchMe();
    if (ended === before) setMe(data);
  }

  function ensureLoaded() {
    if (loaded.value) return Promise.resolve();
    pending ??= reload()
      .catch((error: unknown) => {
        if (error instanceof ApiRequestError && error.status === 401) clear();
      })
      .finally(() => {
        pending = null;
      });
    return pending;
  }

  async function logout() {
    try {
      await deleteSession();
    } finally {
      clear();
    }
  }

  return { me, loaded, replaced, loggedIn, setMe, clear, endReplaced, reload, ensureLoaded, logout };
});
