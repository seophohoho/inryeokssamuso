import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/", component: () => import("./GamePage.vue"), meta: { layout: "game", menu: { label: "홈", order: 0 } } },
];

export default routes;
