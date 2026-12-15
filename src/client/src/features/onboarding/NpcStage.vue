<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import type * as Phaser from "phaser";
import { createGame } from "@/game/createGame";
import { NPC_LINE_KEY, OnboardingScene } from "@/game/scenes/OnboardingScene";

const props = defineProps<{ line: string }>();
const host = ref<HTMLDivElement | null>(null);
let game: Phaser.Game | null = null;

onMounted(() => {
  if (!host.value) return;
  game = createGame(host.value, [OnboardingScene], { width: 960, height: 300 });
  game.registry.set(NPC_LINE_KEY, props.line);
});

watch(
  () => props.line,
  (value) => game?.registry.set(NPC_LINE_KEY, value),
);

onBeforeUnmount(() => {
  game?.destroy(true);
  game = null;
});
</script>

<template>
  <div ref="host" class="stage" role="img" aria-label="접수원 NPC가 말하는 장면"></div>
</template>
