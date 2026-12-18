const SAMPLES = [
  {
    keys: ["공모전", "대회", "해커톤", "마감"],
    answer: "모집 중인 공모전은 이렇게 보여 드립니다.\n1. 예시 AI 서비스 공모전 · 마감 7일 전\n2. 예시 해커톤 · 마감 14일 전",
  },
  {
    keys: ["팀원", "교육생", "백엔드", "프론트"],
    answer: "조건에 맞는 교육생은 이렇게 보여 드립니다.\n1. 예시 교육생 가 · 백엔드 · Django\n2. 예시 교육생 나 · 프론트엔드 · Vue",
  },
  {
    keys: ["모집", "팀"],
    answer: "모집 중인 팀은 이렇게 보여 드립니다.\n1. 예시 팀 가 · 백엔드 1명\n2. 예시 팀 나 · 디자이너 1명",
  },
];

const ELSE = "공모전, 교육생, 모집 중인 팀을 물어보시면 예시를 보여 드립니다.";

export const sampleAnswer = (question: string) => SAMPLES.find(({ keys }) => keys.some((key) => question.includes(key)))?.answer ?? ELSE;
