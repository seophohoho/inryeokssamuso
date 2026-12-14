import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

const featureRoutes = import.meta.glob<{ default: RouteRecordRaw[] }>("./features/*/routes.ts", { eager: true });

export const router = createRouter({
  history: createWebHistory(),
  routes: Object.values(featureRoutes).flatMap((module) => module.default),
});
