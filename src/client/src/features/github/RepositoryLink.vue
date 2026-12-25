<script setup lang="ts">
import { useId } from "vue";
import { REPOSITORY, REPOSITORY_INVITE } from "@/game/links";

const tip = useId();
</script>

<template>
  <a
    :href="REPOSITORY"
    target="_blank"
    rel="noopener noreferrer"
    aria-label="GitHub 레포지토리 (새 탭에서 열림)"
    :aria-describedby="tip"
  >
    <svg width="26" height="26" viewBox="0 0 13 13" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
      <path
        d="M4 0h5v1H4zM2 1h9v1H2zM1 2h11v1H1zM1 3h2v1H1zM4 3h5v1H4zM10 3h2v1H10zM0 4h3v1H0zM5 4h3v1H5zM10 4h3v1H10zM0 5h2v1H0zM11 5h2v1H11zM0 6h2v1H0zM11 6h2v1H11zM0 7h2v1H0zM11 7h2v1H11zM0 8h3v1H0zM10 8h3v1H10zM1 9h3v1H1zM9 9h3v1H9zM1 10h2v1H1zM4 10h1v1H4zM8 10h4v1H8zM2 11h2v1H2zM8 11h3v1H8zM4 12h1v1H4zM8 12h1v1H8z"
      />
    </svg>
    <span>GitHub</span>
    <span :id="tip" class="tip" role="tooltip">{{ REPOSITORY_INVITE }}</span>
  </a>
</template>

<style scoped>
a {
  position: relative;
}

.tip {
  position: absolute;
  bottom: calc(100% + 12px);
  left: 50%;
  display: none;
  width: max-content;
  padding: 8px 14px;
  background: #14192d;
  border: 2px solid #f4f7ff;
  border-radius: 4px;
  color: #f4f7ff;
  font: 16px/1.5 "Galmuri11", monospace;
  text-align: center;
  word-break: keep-all;
  pointer-events: none;
  transform: translateX(-50%);
}

a:focus-visible .tip {
  display: block;
}

@media (hover: hover) {
  a:hover .tip {
    display: block;
  }
}

@media (max-width: 620px) {
  .tip {
    width: 168px;
  }
}
</style>
