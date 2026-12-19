<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from "vue";
import { useRoute } from "vue-router";
import LoginForm from "./LoginForm.vue";
import PasswordResetForm from "./PasswordResetForm.vue";
import PixelCityCanvas, { type TimeOfDay } from "./PixelCityCanvas.vue";
import SignupForm from "./SignupForm.vue";
import "./landing.css";

type AuthMode = "login" | "signup" | "reset";

interface StoryChapter {
  id: string;
  headingTop: string;
  headingAccent: string;
  headingTail: string;
  body: string;
  image: string;
  alt: string;
  caption: string;
  reverse?: boolean;
}

const VALID_TIMES: readonly TimeOfDay[] = ["sunrise", "day", "sunset", "night"];

const STORIES: readonly StoryChapter[] = [
  {
    id: "about",
    headingTop: "SSAFY생들을",
    headingAccent: "모두 한 공간에서",
    headingTail: " 만나요!",
    body: "돌아다니며 SSAFY생들에게 채팅으로 편하게 말을 걸어 소통해보세요.",
    image: "/landing/shot_lobby.png",
    alt: "인력싸무소 로비에서 캐릭터가 이동하며 채팅하는 화면",
    caption: "로비에서 실시간 채팅",
  },
  {
    id: "contests",
    headingTop: "공모전, 해커톤 소식을",
    headingAccent: "한 곳에서",
    headingTail: " 확인해요!",
    body: "SSAFY생들이 도전할 만한 행사를 모아뒀어요. 원하는 조건으로 검색해 바로 찾아보세요.",
    image: "/landing/shot_contests.png",
    alt: "공모전과 해커톤 목록을 확인하는 게시판 화면",
    caption: "공모전 게시판",
    reverse: true,
  },
  {
    id: "recruit",
    headingTop: "공모전, 해커톤, 프로젝트, 스터디까지",
    headingAccent: "팀원을 모아",
    headingTail: " 보세요!",
    body: "모집글을 올리면 SSAFY생으로부터 지원이 들어와요!",
    image: "/landing/shot_recruit.png",
    alt: "프로젝트 팀원 모집글을 등록하고 조회하는 게시판 화면",
    caption: "팀원 모집 게시판",
  },
  {
    id: "board",
    headingTop: "직접",
    headingAccent: "팀 제안을",
    headingTail: " 보내보세요!",
    body: "직무, 캠퍼스, 기술로 원하는 동료를 찾아보세요. 마음에 드는 SSAFY생에게 바로 팀 합류를 제안해요!",
    image: "/landing/shot_board.png",
    alt: "직무와 기술 조건으로 팀원을 검색하는 게시판 화면",
    caption: "팀원 찾기와 합류 제안",
    reverse: true,
  },
  {
    id: "assistant",
    headingTop: "원하는 조건만 말하면",
    headingAccent: "안내원이",
    headingTail: " 바로 알려줘요!",
    body: "원하는 스택이나 모집 중인 팀을 물어보세요. 안내원이 딱 맞는 정보를 바로 찾아줘요.",
    image: "/landing/shot_reception.png",
    alt: "로비 안내원에게 공모전과 팀원을 질문하는 화면",
    caption: "데스크 안내원 질문하기",
  },
  {
    id: "reading",
    headingTop: "원하는 자리에 앉아 공부하고",
    headingAccent: "포인트",
    headingTail: "도 챙겨요!",
    body: "열람실이든 카페든 어떤 의자에서든 공부할 수 있어요. 집중한 시간만큼 포인트가 쌓여요.",
    image: "/landing/shot_reading.png",
    alt: "자리에 앉아 공부할 수 있는 열람실 공간 화면",
    caption: "자리에 앉아 공부하고 포인트 적립",
    reverse: true,
  },
  {
    id: "shop",
    headingTop: "모은 포인트로",
    headingAccent: "나만의 아바타",
    headingTail: "를 꾸며보세요!",
    body: "상점에서 새 의상과 액세서리를 모아 보세요. 옷장에서 자유롭게 코디하고 염색할 수 있어요.",
    image: "/landing/shot_shop.png",
    alt: "포인트로 캐릭터 의상을 고르는 상점 화면",
    caption: "상점과 옷장 꾸미기",
  },
];

const props = withDefaults(
  defineProps<{
    initialMode?: AuthMode;
  }>(),
  {
    initialMode: "login",
  },
);

const route = useRoute();

function isTimeOfDay(value: unknown): value is TimeOfDay {
  return VALID_TIMES.includes(value as TimeOfDay);
}

function detectTimeOfDay(date = new Date()): TimeOfDay {
  const hour = date.getHours();
  if (hour >= 5 && hour < 8) return "sunrise";
  if (hour >= 8 && hour < 17) return "day";
  if (hour >= 17 && hour < 20) return "sunset";
  return "night";
}

function readInitialTime(): TimeOfDay {
  if (isTimeOfDay(route.query.time)) return route.query.time;
  return detectTimeOfDay();
}

const timeOfDay = ref<TimeOfDay>(readInitialTime());
const mode = ref<AuthMode>(props.initialMode);
const resetNotice = ref(route.query.reset === "1");
const revealReady = ref(false);
const visibleIds = ref<Record<string, boolean>>({});
const contentRef = useTemplateRef<HTMLDivElement>("contentRef");
const loginFormRef = useTemplateRef<InstanceType<typeof LoginForm>>("loginFormRef");
const signupFormRef = useTemplateRef<InstanceType<typeof SignupForm>>("signupFormRef");
const resetFormRef = useTemplateRef<InstanceType<typeof PasswordResetForm>>("resetFormRef");
let observer: IntersectionObserver | null = null;

onMounted(() => {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduced || !("IntersectionObserver" in window)) return;
  const root = contentRef.value;
  if (!root) return;
  revealReady.value = true;
  observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const id = (entry.target as HTMLElement).dataset.revealId;
        if (id) visibleIds.value = { ...visibleIds.value, [id]: true };
        observer?.unobserve(entry.target);
      }
    },
    { threshold: 0.26, rootMargin: "0px 0px -90px 0px" },
  );
  root.querySelectorAll<HTMLElement>("[data-reveal-id]").forEach((el) => observer?.observe(el));
});

onBeforeUnmount(() => {
  observer?.disconnect();
  observer = null;
});

watch(
  () => props.initialMode,
  (next) => {
    mode.value = next;
  },
);

async function focusActiveForm() {
  await nextTick();
  if (mode.value === "login") loginFormRef.value?.focusPrimary();
  else if (mode.value === "signup") signupFormRef.value?.focusPrimary();
  else resetFormRef.value?.focusPrimary();
}

function switchMode(next: AuthMode) {
  if (next !== "login") resetNotice.value = false;
  mode.value = next;
}

function handleResetDone() {
  resetNotice.value = true;
  mode.value = "login";
}

function scrollToAuth(targetMode: AuthMode) {
  switchMode(targetMode);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  window.setTimeout(() => {
    void focusActiveForm();
  }, reduced ? 0 : 420);
}
</script>

<template>
  <div class="landing-page" :data-time="timeOfDay">
    <div class="time-switch" role="group" aria-label="시간대 배경 전환">
      <button
        type="button"
        class="time-switch-btn"
        :class="{ 'time-switch-btn-active': timeOfDay === 'sunrise' }"
        :aria-pressed="timeOfDay === 'sunrise'"
        @click="timeOfDay = 'sunrise'"
      >
        <svg width="16" height="16" viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true">
          <rect x="3" y="1" width="2" height="1" fill="var(--lp-warm)" />
          <rect x="2" y="3" width="4" height="2" fill="var(--lp-warm)" />
          <rect x="1" y="4" width="6" height="1" fill="var(--lp-warm)" />
          <rect x="0" y="6" width="8" height="1" fill="currentColor" />
        </svg>
        <span>일출</span>
      </button>
      <button
        type="button"
        class="time-switch-btn"
        :class="{ 'time-switch-btn-active': timeOfDay === 'day' }"
        :aria-pressed="timeOfDay === 'day'"
        @click="timeOfDay = 'day'"
      >
        <svg width="16" height="16" viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true">
          <rect x="3" y="0" width="2" height="1" fill="currentColor" />
          <rect x="3" y="7" width="2" height="1" fill="currentColor" />
          <rect x="0" y="3" width="1" height="2" fill="currentColor" />
          <rect x="7" y="3" width="1" height="2" fill="currentColor" />
          <rect x="2" y="2" width="4" height="4" fill="var(--lp-warm)" />
        </svg>
        <span>낮</span>
      </button>
      <button
        type="button"
        class="time-switch-btn"
        :class="{ 'time-switch-btn-active': timeOfDay === 'sunset' }"
        :aria-pressed="timeOfDay === 'sunset'"
        @click="timeOfDay = 'sunset'"
      >
        <svg width="16" height="16" viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true">
          <rect x="2" y="2" width="4" height="3" fill="var(--lp-warm)" />
          <rect x="1" y="4" width="6" height="1" fill="var(--lp-accent)" />
          <rect x="0" y="6" width="8" height="1" fill="currentColor" />
        </svg>
        <span>일몰</span>
      </button>
      <button
        type="button"
        class="time-switch-btn"
        :class="{ 'time-switch-btn-active': timeOfDay === 'night' }"
        :aria-pressed="timeOfDay === 'night'"
        @click="timeOfDay = 'night'"
      >
        <svg width="16" height="16" viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true">
          <rect x="3" y="1" width="3" height="1" fill="var(--lp-warm)" />
          <rect x="2" y="2" width="2" height="4" fill="var(--lp-warm)" />
          <rect x="3" y="6" width="3" height="1" fill="var(--lp-warm)" />
          <rect x="4" y="2" width="1" height="1" fill="var(--lp-warm)" />
          <rect x="4" y="5" width="1" height="1" fill="var(--lp-warm)" />
        </svg>
        <span>밤</span>
      </button>
    </div>

    <section id="top" class="landing-hero">
      <PixelCityCanvas :mode="timeOfDay" />

      <main class="landing-frame" :class="{ 'landing-frame-wide': mode !== 'login' }">
        <header class="landing-brand" :class="{ 'landing-brand-compact': mode !== 'login' }">
          <h1 class="landing-logo-wrap">
            <img
              src="/landing/title_logo.png"
              width="486"
              height="105"
              alt="인력싸무소"
              class="landing-logo"
            />
          </h1>
          <p v-if="mode === 'login'" class="landing-tagline">
            SSAFY 교육생이 소통하고 팀도 구하는 공간
          </p>
        </header>

        <Transition name="frame-swap" mode="out-in" @after-enter="focusActiveForm">
          <LoginForm
            v-if="mode === 'login'"
            key="login"
            ref="loginFormRef"
            :reset-notice="resetNotice"
            @switch-mode="switchMode"
          />
          <SignupForm
            v-else-if="mode === 'signup'"
            key="signup"
            ref="signupFormRef"
            @switch-mode="switchMode"
          />
          <PasswordResetForm
            v-else
            key="reset"
            ref="resetFormRef"
            @switch-mode="switchMode"
            @reset-done="handleResetDone"
          />
        </Transition>
      </main>

      <a href="#about" class="landing-scroll-cue" aria-label="기능 둘러보기로 이동">
        <span>둘러보기</span>
        <svg
          width="14"
          height="10"
          viewBox="0 0 7 5"
          shape-rendering="crispEdges"
          class="landing-scroll-arrow"
          aria-hidden="true"
        >
          <rect x="0" y="0" width="7" height="1" fill="currentColor" />
          <rect x="1" y="1" width="5" height="1" fill="currentColor" />
          <rect x="2" y="2" width="3" height="1" fill="currentColor" />
          <rect x="3" y="3" width="1" height="1" fill="currentColor" />
        </svg>
      </a>
    </section>

    <div ref="contentRef" class="landing-content" :class="{ 'reveal-ready': revealReady }">
      <template v-for="(story, idx) in STORIES" :key="story.id">
        <div v-if="idx > 0" class="landing-divider">
          <div class="landing-divider-line"></div>
        </div>

        <section
          :id="story.id"
          class="landing-section"
          :data-reveal-id="story.id"
          :class="{ 'is-visible': visibleIds[story.id] }"
        >
          <div class="landing-story" :class="{ 'landing-story-reverse': story.reverse }">
            <div class="landing-story-copy">
              <h2 class="landing-heading reveal-title">
                {{ story.headingTop }}<br />
                <span class="landing-heading-accent">{{ story.headingAccent }}</span>{{ story.headingTail }}
              </h2>
              <p class="landing-lead reveal-body">{{ story.body }}</p>
            </div>

            <figure class="landing-showcase reveal-media">
              <img
                :src="story.image"
                width="1280"
                height="720"
                :alt="story.alt"
                class="landing-showcase-img"
              />
              <figcaption class="landing-showcase-caption">
                {{ story.caption }}
              </figcaption>
            </figure>
          </div>
        </section>
      </template>

      <section
        class="landing-cta-band"
        data-reveal-id="cta"
        :class="{ 'is-visible': visibleIds.cta }"
      >
        <div class="landing-cta">
          <h2 class="landing-cta-title reveal-title">지금 바로 들어와 보세요</h2>
          <p class="landing-cta-sub reveal-body">
            Mattermost 계정만 있으면 금방 시작할 수 있어요.
          </p>
          <div class="landing-cta-actions reveal-media">
            <button type="button" class="lp-btn" @click="scrollToAuth('login')">
              로그인하기
            </button>
            <button type="button" class="lp-btn-secondary" @click="scrollToAuth('signup')">
              회원가입
            </button>
          </div>
        </div>

        <footer class="landing-footer">
          <p class="landing-footer-text">© 2026 인력싸무소</p>
        </footer>
      </section>
    </div>
  </div>
</template>
