export const onboardingSteps = ["intro", "github", "affiliation", "tech"] as const;

export type OnboardingStep = (typeof onboardingSteps)[number];

export const npcLines: Record<OnboardingStep, string> = {
  intro: "어서 오세요! 이제 당신에 대해서 이해를 하고 싶네요. 몇 가지만 여쭤봐도 될까요?",
  github: "GitHub 아이디가 있다면 알려 주세요. 없으면 비워 두고 다음으로 넘어가도 괜찮아요.",
  affiliation: "어느 캠퍼스, 몇 기, 몇 반이세요? 거짓없이 작성해주시면 감사하겠습니다.",
  tech: "마지막이에요. 자주 쓰거나 관심 있는 기술을 해시태그처럼 골라 주세요.",
};

export const githubErrorCodes = ["GITHUB_USER_NOT_FOUND", "GITHUB_UNAVAILABLE", "GITHUB_ALREADY_LINKED"];

export const fieldSteps: Record<string, OnboardingStep> = {
  github_login: "github",
  github_consent: "github",
  campus: "affiliation",
  cohort: "affiliation",
  class_no: "affiliation",
  technology_ids: "tech",
};
