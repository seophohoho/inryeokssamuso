import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/health", component: () => import("./HealthPage.vue"), meta: { public: true, layout: "auth" } },
];

export default routes;
