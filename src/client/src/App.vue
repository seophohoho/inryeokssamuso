<script setup lang="ts">
import { computed } from "vue";
import { RouterView, useRoute } from "vue-router";
import AppLayout from "@/shared/layout/AppLayout.vue";
import AuthLayout from "@/shared/layout/AuthLayout.vue";

const route = useRoute();
const layout = computed(() => (route.meta.layout === "auth" ? AuthLayout : AppLayout));
</script>

<template>
  <component :is="layout">
    <RouterView />
  </component>
</template>
