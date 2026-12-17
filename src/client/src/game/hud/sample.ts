export interface ChatLine {
  who: string;
  words: string;
  mine: boolean;
}

export const SAMPLE_CROWD = [12, 31, 50, 4, 0];

export const SAMPLE_CHAT: ChatLine[] = [
  { who: "vue_lee", words: "안녕하세요! 프론트 같이하실 분 찾고 있어요.", mine: false },
  { who: "figma_han", words: "게시판에 글 올려 두셨나요?", mine: false },
  { who: "vue_lee", words: "네, 팀원 모집 게시판에 있습니다.", mine: false },
];
