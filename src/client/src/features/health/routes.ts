import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/", redirect: "/health" },
  { path: "/health", component: () => import("./HealthPage.vue") },
];

export default routes;
