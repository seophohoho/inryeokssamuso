import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/", component: () => import("./HomePage.vue"), meta: { menu: { label: "홈", order: 0 } } },
];

export default routes;
