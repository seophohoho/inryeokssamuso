import type { RouteRecordRaw } from "vue-router";

const guestMeta = { public: true, guestOnly: true, layout: "auth" } as const;

const routes: RouteRecordRaw[] = [
  { path: "/login", component: () => import("./LoginPage.vue"), meta: guestMeta },
  { path: "/signup", component: () => import("./SignupPage.vue"), meta: guestMeta },
  { path: "/password-reset", component: () => import("./PasswordResetPage.vue"), meta: guestMeta },
];

export default routes;
