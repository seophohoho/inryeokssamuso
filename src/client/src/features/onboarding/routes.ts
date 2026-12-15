import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/onboarding", component: () => import("./OnboardingPage.vue"), meta: { onboarding: true } },
];

export default routes;
