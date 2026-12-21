import type { RouteRecordRaw } from "vue-router";

const landingMeta = { public: true, guestOnly: true, layout: "game" } as const;

const routes: RouteRecordRaw[] = [
  { path: "/login", component: () => import("./LandingPage.vue"), props: { initialMode: "login" }, meta: landingMeta },
  { path: "/signup", component: () => import("./LandingPage.vue"), props: { initialMode: "signup" }, meta: landingMeta },
  {
    path: "/password-reset",
    component: () => import("./LandingPage.vue"),
    props: { initialMode: "reset" },
    meta: landingMeta,
  },
];

export default routes;
