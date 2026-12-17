import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";
import { onSessionExpired } from "@/shared/api/request";
import { useAuthStore } from "@/shared/auth/store";

declare module "vue-router" {
  interface RouteMeta {
    public?: boolean;
    guestOnly?: boolean;
    layout?: "app" | "auth" | "game";
    onboarding?: boolean;
    menu?: { label: string; order: number };
  }
}

const featureRoutes = import.meta.glob<{ default: RouteRecordRaw[] }>("./features/*/routes.ts", { eager: true });

const notFoundRoute: RouteRecordRaw = {
  path: "/:pathMatch(.*)*",
  component: () => import("./shared/layout/NotFoundPage.vue"),
  meta: { public: true, layout: "auth" },
};

export const router = createRouter({
  history: createWebHistory(),
  routes: [...Object.values(featureRoutes).flatMap((module) => module.default), notFoundRoute],
});

router.beforeEach(async (to) => {
  const auth = useAuthStore();
  await auth.ensureLoaded();
  if (!to.meta.public && !auth.loggedIn) {
    return { path: "/login", query: { redirect: to.fullPath } };
  }
  if (to.meta.guestOnly && auth.loggedIn) {
    return "/";
  }
  if (auth.me && !to.meta.public) {
    if (auth.me.needs_onboarding && !to.meta.onboarding) return "/onboarding";
    if (!auth.me.needs_onboarding && to.meta.onboarding) return "/";
  }
});

onSessionExpired(() => {
  const auth = useAuthStore();
  if (!auth.loggedIn) return;
  auth.clear();
  router.push({ path: "/login", query: { redirect: router.currentRoute.value.fullPath } });
});
