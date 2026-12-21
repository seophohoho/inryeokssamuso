export type Step = "intro" | "github" | "affiliation" | "interest" | "tech" | "avatar";

export const LINES: Record<Step, string> = {
  intro: "인력싸무소에 오신 것을 환영합니다!",
  github: "GitHub 계정이 있다면 인증해 주세요. 없으면 그냥 다음으로 넘어가도 괜찮아요.",
  affiliation: "어느 캠퍼스, 몇 기, 몇 반이세요? 거짓없이 작성해주시면 감사하겠습니다.",
  interest: "어떤 일을 하고 싶은지, 어떤 분야에 관심이 있는지 골라 주세요.",
  tech: "사용 가능한 기술을 골라주세요",
  avatar: "이제 당신의 아바타를 생성해주세요!",
};

export const ABOUT = "당신에 대해서 알고 싶어요. 몇 가지만 여쭤보겠습니다.";

export const CONSENT = {
  label: "GitHub 공개 활동 수집에 동의합니다. (선택)",
  columns: [
    [
      {
        heading: "수집 항목",
        items: ["GitHub 계정 번호와 아이디", "공개 저장소 정보(이름, 설명, 주 언어, 주제, 주소, 마지막 푸시 시각, 포크·보관 여부)", "최근 1년의 날짜별 기여 횟수", "GitHub 접근 토큰(암호화해 보관)", "비공개 저장소는 가져오지 않습니다."],
      },
    ],
    [
      { heading: "이용 목적", items: ["프로젝트 경험과 기술 파악", "저장소의 언어와 주제를 프로필 기술에 추가", "팀원 탐색과 AI 추천의 근거", "프로필 화면에 저장소와 잔디 합계 표시"] },
      { heading: "수집 시점과 보유 기간", items: ["연동할 때와 주기적으로 수집합니다.", "연동을 해제할 때까지 이용합니다.", "프로필 수정에서 동의를 끄면 연동을 해제합니다.", "해제하면 GitHub의 앱 승인도 취소합니다."] },
    ],
  ],
  refusal: "동의하지 않아도 다른 기능은 그대로 쓸 수 있습니다. GitHub 정보만 프로필에 반영되지 않습니다.",
};

export const GITHUB_CODES = ["GITHUB_AUTHORIZATION_REQUIRED", "GITHUB_ALREADY_LINKED"];

export const FIELD_STEPS: Record<string, Step> = {
  github: "github",
  github_consent: "github",
  campus: "affiliation",
  cohort: "affiliation",
  class_no: "affiliation",
  desired_roles: "interest",
  interest_domains: "interest",
  technology_ids: "tech",
};
