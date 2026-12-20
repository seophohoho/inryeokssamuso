import type { RouteRecordRaw } from "vue-router";

const routes: RouteRecordRaw[] = [
  { path: "/github/connected", component: () => import("./GithubConnectedPage.vue"), meta: { layout: "auth" } },
];

export default routes;
