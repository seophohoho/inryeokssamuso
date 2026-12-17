import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/contests", component: () => import("./ContestListPage.vue"), meta: { menu: { label: "공모전", order: 3 } } },
  { path: "/contests/:contestId", component: () => import("./ContestDetailPage.vue") },
];

export default routes;
