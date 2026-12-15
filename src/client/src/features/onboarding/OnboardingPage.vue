<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import profileSchema from "@shared/schemas/profile.json";
import affiliations from "@shared/config/affiliations.json";
import type { OnboardingInput, Technology } from "@shared/types/contracts";
import { describeError, emptyError } from "@/shared/api/errors";
import { ApiRequestError } from "@/shared/api/request";
import { useAuthStore } from "@/shared/auth/store";
import { fetchTechnologies, saveOnboarding } from "./api";
import { githubConsent } from "./githubConsent";
import NpcStage from "./NpcStage.vue";
import { fieldSteps, githubErrorCodes, npcLines, onboardingSteps, type OnboardingStep } from "./script";

const router = useRouter();
const auth = useAuthStore();

const githubPattern = new RegExp(profileSchema.$defs.onboarding_input.properties.github_login.pattern);

const index = ref(0);
const step = computed<OnboardingStep>(() => onboardingSteps[index.value]);
const isLast = computed(() => index.value === onboardingSteps.length - 1);
const questionCount = onboardingSteps.length - 1;

const form = reactive({
  githubLogin: "",
  githubConsent: false,
  campus: "",
  cohort: "",
  classNo: "",
  technologyIds: [] as string[],
});

const technologies = ref<Technology[]>([]);
const techState = ref<"loading" | "ready" | "failed">("loading");
const error = ref(emptyError());
const saving = ref(false);

onMounted(async () => {
  try {
    const { data } = await fetchTechnologies();
    technologies.value = data;
    techState.value = "ready";
  } catch {
    techState.value = "failed";
  }
});

function toggleTechnology(id: string) {
  const at = form.technologyIds.indexOf(id);
  if (at >= 0) form.technologyIds.splice(at, 1);
  else form.technologyIds.push(id);
}

function validateStep() {
  error.value = emptyError();
  if (step.value !== "github") return true;
  const login = form.githubLogin.trim();
  if (!login) return true;
  if (!githubPattern.test(login)) {
    error.value = { message: "", fields: { github_login: ["GitHub 아이디 형식이 올바르지 않습니다."] } };
    return false;
  }
  if (!form.githubConsent) {
    error.value = { message: "", fields: { github_consent: ["GitHub 아이디를 저장하려면 수집에 동의해 주세요."] } };
    return false;
  }
  return true;
}

function next() {
  if (!validateStep()) return;
  index.value += 1;
}

function back() {
  error.value = emptyError();
  index.value -= 1;
}

function buildBody() {
  const body: OnboardingInput = {};
  const login = form.githubLogin.trim();
  if (login) {
    body.github_login = login;
    body.github_consent = true;
  }
  if (form.campus) body.campus = form.campus as OnboardingInput["campus"];
  if (form.cohort) body.cohort = Number(form.cohort) as OnboardingInput["cohort"];
  if (form.classNo) body.class_no = Number(form.classNo) as OnboardingInput["class_no"];
  if (form.technologyIds.length) body.technology_ids = [...form.technologyIds];
  return body;
}

function stepOfError(caught: unknown) {
  if (caught instanceof ApiRequestError) {
    if (githubErrorCodes.includes(caught.body.code)) return "github";
    const field = Object.keys(caught.body.fields ?? {}).find((name) => name in fieldSteps);
    if (field) return fieldSteps[field];
  }
  return null;
}

async function save(body: OnboardingInput) {
  error.value = emptyError();
  saving.value = true;
  try {
    await saveOnboarding(body);
    await auth.reload();
    await router.replace("/");
  } catch (caught) {
    error.value = describeError(caught);
    const target = stepOfError(caught);
    if (target) index.value = onboardingSteps.indexOf(target);
  } finally {
    saving.value = false;
  }
}

const submit = () => {
  if (!validateStep()) return;
  return save(buildBody());
};

const skipAll = () => save({});
</script>

<template>
  <h1>{{ auth.me?.nickname }}님을 알려 주세요</h1>
  <p class="muted">모두 선택 항목입니다. 건너뛰어도 서비스를 쓸 수 있습니다.</p>

  <NpcStage :line="npcLines[step]" />
  <p class="sr-only" aria-live="polite">{{ npcLines[step] }}</p>

  <section class="card panel">
    <p v-if="step !== 'intro'" class="progress">질문 {{ index }} / {{ questionCount }}</p>
    <p v-if="error.message" class="notice notice-error" role="alert">{{ error.message }}</p>

    <div v-if="step === 'intro'" class="panel-actions">
      <button type="button" class="button" @click="next">좋아요</button>
    </div>

    <form v-else-if="step === 'github'" class="form" @submit.prevent="next">
      <div class="field">
        <label for="onboarding-github">GitHub 아이디</label>
        <input id="onboarding-github" v-model="form.githubLogin" type="text" autocomplete="off" placeholder="예: octocat" />
        <span class="field-hint">저장할 때 GitHub에 실제로 있는 아이디인지 확인합니다.</span>
        <p v-for="message in error.fields.github_login" :key="message" class="field-error">{{ message }}</p>
      </div>
      <div class="consent-box" tabindex="0" aria-label="GitHub 공개 활동 수집 안내">
        <section v-for="section in githubConsent.sections" :key="section.heading">
          <h3>{{ section.heading }}</h3>
          <ul>
            <li v-for="item in section.items" :key="item">{{ item }}</li>
          </ul>
        </section>
        <p class="muted">{{ githubConsent.refusal }}</p>
      </div>
      <label class="check">
        <input v-model="form.githubConsent" type="checkbox" />
        {{ githubConsent.label }}
      </label>
      <p v-for="message in error.fields.github_consent" :key="message" class="field-error">{{ message }}</p>
      <div class="panel-actions">
        <button type="button" class="button-quiet" @click="back">이전</button>
        <button type="submit" class="button">{{ form.githubLogin.trim() ? "다음" : "건너뛰고 다음" }}</button>
      </div>
    </form>

    <form v-else-if="step === 'affiliation'" class="form" @submit.prevent="next">
      <div class="field">
        <label for="onboarding-campus">캠퍼스</label>
        <select id="onboarding-campus" v-model="form.campus">
          <option value="">선택 안 함</option>
          <option v-for="campus in affiliations.campuses" :key="campus.campus_code" :value="campus.campus_code">{{ campus.name }}</option>
        </select>
        <p v-for="message in error.fields.campus" :key="message" class="field-error">{{ message }}</p>
      </div>
      <div class="field">
        <label for="onboarding-cohort">기수</label>
        <select id="onboarding-cohort" v-model="form.cohort">
          <option value="">선택 안 함</option>
          <option v-for="cohort in affiliations.cohorts" :key="cohort" :value="String(cohort)">{{ cohort }}기</option>
        </select>
        <p v-for="message in error.fields.cohort" :key="message" class="field-error">{{ message }}</p>
      </div>
      <div class="field">
        <label for="onboarding-class">반</label>
        <select id="onboarding-class" v-model="form.classNo">
          <option value="">선택 안 함</option>
          <option v-for="classNo in affiliations.classes" :key="classNo" :value="String(classNo)">{{ classNo }}반</option>
        </select>
        <p v-for="message in error.fields.class_no" :key="message" class="field-error">{{ message }}</p>
      </div>
      <div class="panel-actions">
        <button type="button" class="button-quiet" @click="back">이전</button>
        <button type="submit" class="button">{{ form.campus || form.cohort || form.classNo ? "다음" : "건너뛰고 다음" }}</button>
      </div>
    </form>

    <form v-else class="form" @submit.prevent="submit">
      <p v-if="techState === 'loading'" class="muted">기술 목록을 불러오는 중입니다.</p>
      <p v-else-if="techState === 'failed'" class="notice notice-error" role="alert">기술 목록을 불러오지 못했습니다. 건너뛰어도 됩니다.</p>
      <p v-else-if="technologies.length === 0" class="empty">아직 등록된 기술이 없습니다.</p>
      <div v-else class="chips" role="group" aria-label="기술 선택">
        <button
          v-for="technology in technologies"
          :key="technology.id"
          type="button"
          class="chip"
          :class="{ 'chip-on': form.technologyIds.includes(technology.id) }"
          :aria-pressed="form.technologyIds.includes(technology.id)"
          @click="toggleTechnology(technology.id)"
        >
          #{{ technology.name }}
        </button>
      </div>
      <p v-for="message in error.fields.technology_ids" :key="message" class="field-error">{{ message }}</p>
      <div class="panel-actions">
        <button type="button" class="button-quiet" :disabled="saving" @click="back">이전</button>
        <button type="submit" class="button" :disabled="saving">{{ saving ? "저장 중" : "완료" }}</button>
      </div>
    </form>

    <div class="panel-foot">
      <button type="button" class="button-quiet" :disabled="saving" @click="skipAll">전부 건너뛰고 시작하기</button>
    </div>
  </section>
</template>
