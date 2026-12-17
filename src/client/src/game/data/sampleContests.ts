import type { ContestDetail, ContestKind, ContestSummary } from "@shared/types/contracts";

type Row = [title: string, kind: keyof typeof KINDS, organizer: string | null, from: number, to: number, technologies: string, summary: string, eligibility: string | null, isOther?: true];

const KINDS = { 공모전: "CONTEST", 해커톤: "HACKATHON", 행사: "EVENT", 기타: "OTHER" } as const satisfies Record<string, ContestKind>;
const DAY = 86_400_000;

const ROWS: Row[] = [
  ["교육 데이터 해커톤", "해커톤", "누리배움재단", -6, 12, "Python, PostgreSQL", "학습 기록을 분석해 새 서비스를 제안하는 이틀짜리 해커톤입니다.", "대학생과 취업 준비생, 2~5명"],
  ["시민이 쓰는 공공데이터 공모전", "공모전", "가온시", -12, 20, "Python, Vue", "공개된 공공데이터로 만든 웹이나 앱을 받습니다.", "누구나, 개인 또는 5명까지"],
  ["겨울 게임잼", "해커톤", "별마당 게임 모임", -3, 5, "Unity, Phaser", "주제어 하나로 이틀 안에 게임을 만듭니다.", null],
  ["탄소 줄이기 아이디어 공모전", "공모전", "푸른내일 협회", -20, 9, "", "생활 속 탄소를 줄이는 서비스 기획안을 받습니다.", "만 19세 이상 누구나"],
  ["AI 챗봇 만들기 대회", "공모전", "미르소프트", -8, 25, "Python, FastAPI, PyTorch", "주어진 문서를 읽고 답하는 챗봇의 정확도를 겨룹니다.", "4명까지"],
  ["클라우드 배포 실습 행사", "행사", "구름다리 개발자 모임", -2, 3, "AWS, Docker, Kubernetes", "하루 동안 배포 환경을 함께 만들어 봅니다.", "선착순 60명"],
  ["스마트시티 해커톤", "해커톤", "한울시", 4, 30, "JavaScript, Go", "교통과 안전 데이터를 쓰는 도시 서비스를 만듭니다.", "3~5명 팀"],
  ["핀테크 서비스 공모전", "공모전", "두레금융", -15, 14, "Java, Spring, Kafka", "열린 금융 API로 만든 서비스를 받습니다.", "대학생과 대학원생"],
  ["모바일 앱 공모전", "공모전", "다온통신", -10, 18, "Kotlin, Swift, Flutter", "출시할 수 있는 수준의 앱을 받습니다.", null],
  ["오픈소스 기여 행사", "행사", "여럿이코드", 2, 16, "Go, TypeScript", "멘토와 함께 첫 기여를 해 보는 4주 과정입니다.", "기초 문법을 아는 분"],
  ["의료 영상 분석 대회", "공모전", "새봄의료원", -9, 22, "PyTorch, Python", "영상에서 이상 부위를 찾는 모델을 겨룹니다.", "의료 자료 이용 서약이 필요합니다."],
  ["웹 접근성 개선 공모전", "공모전", "모두의화면", -18, 7, "Vue, React, JavaScript", "기존 화면을 누구나 쓸 수 있게 고친 사례를 받습니다.", "개인 또는 3명까지"],
  ["대학생 창업 해커톤", "해커톤", "나래창업원", -5, 10, "", "사흘 동안 사업 모델과 시제품을 함께 만듭니다.", "대학생 3~6명"],
  ["검색 품질 겨루기", "공모전", "찾다연구소", 1, 28, "Elasticsearch, Python", "같은 글 묶음에서 누가 더 잘 찾는지 겨룹니다.", null],
  ["제조 데이터 해커톤", "해커톤", "든든제조", -4, 8, "Python, Kafka", "공장 센서 기록에서 고장을 미리 알아냅니다.", "2~4명"],
  ["청년 정책 서비스 공모전", "공모전", "이음청년센터", -22, 2, "", "청년 정책을 쉽게 찾는 방법을 제안받습니다.", "만 19~34세"],
  ["관광 앱 공모전", "공모전", "바람길관광회", -7, 33, "Flutter, React", "지역 관광 정보를 담은 앱을 받습니다.", null],
  ["보안 문제 풀이 대회", "공모전", "자물쇠동아리", 6, 13, "C++, Python", "웹과 시스템 문제를 푸는 온라인 대회입니다.", "개인 참가"],
  ["개발자 송년회", "행사", "구름다리 개발자 모임", -14, 4, "", "한 해 동안 배운 것을 10분씩 나눕니다.", "발표자는 따로 신청"],
  ["추천 시스템 경진대회", "공모전", "고른가게", -11, 19, "Python, PyTorch, Redis", "구매 기록으로 다음에 살 물건을 맞힙니다.", "5명까지"],
  ["메타버스 공간 꾸미기 공모전", "공모전", "별마당 게임 모임", -1, 26, "Phaser, Unity", "브라우저에서 돌아다니는 공간을 만들어 냅니다.", null],
  ["농촌 문제 해결 해커톤", "해커톤", "들녘마을회", 8, 24, "Python, Node.js", "일손과 유통 문제를 기술로 풀어 봅니다.", "숙소를 드립니다. 4명까지"],
  ["학교 안전 앱 공모전", "공모전", "누리배움재단", -16, 11, "Kotlin, Spring", "등하굣길을 안전하게 만드는 앱을 받습니다.", "학생과 교사"],
  ["데이터 시각화 공모전", "공모전", "가온시", -13, 15, "Vue, Python", "도시 통계를 한 장의 화면으로 보여 주세요.", null],
  ["음성 인식 해커톤", "해커톤", "미르소프트", 3, 17, "PyTorch, FastAPI", "사투리 음성을 글로 옮기는 과제를 풉니다.", "2~4명"],
  ["쿠버네티스 입문 강연", "행사", "여럿이코드", -3, 1, "Kubernetes, Docker", "처음 배우는 사람을 위한 두 시간 강연입니다.", "온라인 무료"],
  ["임팩트 서비스 공모전", "공모전", "온마음재단", -19, 21, "", "돌봄과 장애 문제를 다루는 서비스를 받습니다.", "비영리 단체도 가능"],
  ["블록 코딩 교육 자료 공모전", "공모전", "누리배움재단", -9, 6, "JavaScript", "초등학생이 쓸 수업 자료를 받습니다.", null],
  ["물류 최적화 대회", "공모전", "빠른길물류", -6, 29, "Python, C++", "배송 차량의 길을 가장 짧게 만드는 문제입니다.", "3명까지"],
  ["하루 완성 API 해커톤", "해커톤", "구름다리 개발자 모임", 5, 9, "Django, FastAPI, Spring", "아침에 과제를 받고 저녁에 발표합니다.", "백엔드 2명 이상"],
  ["기후 데이터 분석 공모전", "공모전", "푸른내일 협회", -17, 13, "Python, PostgreSQL", "30년치 날씨 기록에서 변화를 찾아 주세요.", null],
  ["포트폴리오 봐 드립니다", "행사", "나래창업원", -2, 7, "", "현직 개발자가 30분씩 포트폴리오를 봅니다.", "취업 준비생 40명"],
  ["반려동물 서비스 공모전", "공모전", "함께걷개", -8, 23, "React, Node.js", "반려동물과 사는 일을 돕는 서비스를 받습니다.", null],
  ["실시간 서비스 해커톤", "해커톤", "다온통신", -1, 12, "Node.js, Redis, Kafka", "동시에 접속하는 사람이 많은 서비스를 만듭니다.", "2~5명"],
  ["전통시장 살리기 공모전", "공모전", "한울시", -21, 3, "", "시장 손님을 늘리는 앱이나 기획을 받습니다.", "지역 제한 없음"],
  ["글자 인식 경진대회", "공모전", "찾다연구소", 7, 35, "PyTorch, C++", "찍은 영수증에서 글자를 읽는 문제입니다.", "5명까지"],
  ["디자인 시스템 나눔 행사", "행사", "모두의화면", 1, 10, "Figma, Vue", "서로의 디자인 시스템을 보여 주고 의견을 나눕니다.", null],
  ["건강 기록 앱 공모전", "공모전", "새봄의료원", -5, 27, "Swift, Kotlin, Flutter", "꾸준히 쓰게 만드는 건강 기록 앱을 찾습니다.", "개인 또는 4명까지"],
  ["재난 알림 해커톤", "해커톤", "가온시", -7, 5, "Go, Kafka, AWS", "몇 초 안에 많은 사람에게 알리는 방법을 찾습니다.", "3~5명"],
  ["책 추천 서비스 공모전", "공모전", "글숲도서관", -10, 16, "Python, Elasticsearch", "대출 기록으로 다음에 읽을 책을 권해 주세요.", null],
  ["가을 알고리즘 대회", "공모전", "셈틀학회", -40, -12, "C++, Java, Python", "세 시간 동안 여덟 문제를 푸는 개인전입니다.", "대학생"],
  ["하반기 빅데이터 해커톤", "해커톤", "고른가게", -35, -8, "Python, Kafka", "판매 기록으로 재고를 예측했습니다.", "4명까지"],
  ["로봇 청소 경로 대회", "공모전", "든든제조", -30, -5, "C++", "좁은 방을 빠짐없이 도는 길을 찾는 문제였습니다.", null],
  ["신입 개발자 박람회", "행사", "나래창업원", -25, -2, "", "스무 곳의 회사가 채용 상담을 했습니다.", "누구나"],
  ["독서 감상문 공모전", "공모전", "글숲도서관", -10, 20, "", "올해 읽은 책의 감상문을 받습니다.", "누구나", true],
  ["겨울 풍경 사진 공모전", "공모전", "바람길관광회", -5, 30, "", "지역의 겨울 풍경 사진을 받습니다.", "1인 3점까지", true],
  ["지역 노래 짓기 대회", "기타", "들녘마을회", -8, 14, "", "마을을 담은 노래를 받습니다.", null, true],
  ["청소년 토론 대회", "기타", "이음청년센터", 3, 18, "", "두 사람이 한 팀으로 찬반 토론을 합니다.", "중고등학생", true],
  ["손글씨 엽서 공모전", "공모전", "온마음재단", -12, 8, "", "고마운 사람에게 쓴 엽서를 전시합니다.", null, true],
  ["플리마켓 참가자 모집", "행사", "한울시", -4, 6, "", "직접 만든 물건을 파는 장터입니다.", "참가비 없음", true],
];

export interface SampleContest extends ContestDetail {
  is_dev_related: boolean;
}

export const shifted = (days: number) => new Date(Date.now() + days * DAY);
const dayOf = (days: number) => shifted(days).toLocaleDateString("sv-SE", { timeZone: "Asia/Seoul" });

export const CONTESTS = ROWS.map(([source_title, kind, organizer, from, to, technologies, summary, eligibility, isOther], i): SampleContest => ({
  id: `c${i + 1}`,
  source_title,
  source_url: `https://example.com/contests/${i + 1}`,
  source_category: null,
  source_description: summary,
  source_published_at: shifted(-0.5 - i * 0.8).toISOString(),
  kind: KINDS[kind],
  is_dev_related: !isOther,
  summary,
  organizer,
  apply_starts_on: dayOf(from),
  apply_ends_on: dayOf(to),
  eligibility,
  technologies: technologies ? technologies.split(", ").map((name) => ({ id: name, name })) : [],
}));

export const briefOf = ({ id, source_title, kind, summary, organizer, apply_starts_on, apply_ends_on, technologies, source_published_at }: ContestDetail): ContestSummary => ({
  id, source_title, kind, summary, organizer, apply_starts_on, apply_ends_on, technologies, source_published_at,
});
