import type { ParticipationStatus, Project, StudentDetail } from "@shared/types/contracts";

type Row = [nickname: string, mattermost: string | null, state: "찾음" | "있음" | "쉼", roles: string, domains: string, technologies: string, introduction: string | null, project?: [title: string, role: string, description: string]];

const STATES: Record<Row[2], ParticipationStatus> = { 찾음: "SEEKING", 있음: "IN_TEAM", 쉼: "NOT_SEEKING" };

const ROWS: Row[] = [
  ["react_yoon", "yoon_react", "찾음", "프론트엔드", "커머스, 교육", "React, TypeScript", "화면 상태를 단순하게 나누는 일을 좋아합니다.", ["중고 책 장터", "프론트엔드", "검색과 채팅 화면을 만들었습니다."]],
  ["phaser_seo", null, "찾음", "게임, 프론트엔드", "게임", "Phaser, JavaScript", "브라우저 게임을 만듭니다. 도트 그림도 조금 그립니다."],
  ["vue_lee", "lee_front", "찾음", "프론트엔드", "교육, 데이터", "Vue, TypeScript", "차트와 표가 많은 화면을 만들어 봤습니다."],
  ["figma_han", null, "찾음", "디자인", "교육", "Figma", "화면 흐름을 그리고 바로 시험해 보는 편입니다."],
  ["data_choi", "choi_data", "찾음", "데이터", "데이터, 추천", "Python, Elasticsearch", "추천 결과를 숫자로 비교하는 일을 좋아합니다."],
  ["java_moon", "moon_java", "찾음", "백엔드", "금융", "Java, Spring, PostgreSQL", null],
  ["infra_park", "park_infra", "찾음", "인프라, 백엔드", "클라우드", "Docker, Redis", "배포를 한 번에 끝내는 환경을 만듭니다."],
  ["spring_oh", "oh_spring", "있음", "백엔드", "예약", "Java, Spring", "동시에 몰리는 요청을 다루는 일에 관심이 있습니다."],
  ["kotlin_ryu", "ryu_kotlin", "찾음", "모바일", "생활, 건강", "Kotlin, Spring", "안드로이드 앱을 두 번 출시해 봤습니다.", ["물 마시기 알림", "모바일", "알림이 밀리지 않도록 예약 방식을 바꿨습니다."]],
  ["swift_nam", null, "찾음", "모바일", "여행", "Swift", "지도와 사진이 있는 앱을 만들고 싶습니다."],
  ["flutter_bae", "bae_flutter", "찾음", "모바일, 프론트엔드", "커머스", "Flutter, JavaScript", "한 번 짜서 두 군데에 올리는 방식을 좋아합니다."],
  ["next_jung", "jung_next", "찾음", "프론트엔드", "콘텐츠", "Next.js, React, TypeScript", "첫 화면이 빨리 뜨는 서비스를 만드는 데 관심이 많습니다.", ["동네 소식지", "프론트엔드", "글 목록을 미리 그려 첫 화면 시간을 절반으로 줄였습니다."]],
  ["node_shin", "shin_node", "찾음", "백엔드", "소셜", "Node.js, MongoDB, Redis", "실시간 알림과 채팅을 만들어 봤습니다."],
  ["fast_kwon", "kwon_fast", "찾음", "백엔드, 데이터", "데이터", "FastAPI, Python, PostgreSQL", "모델 결과를 API로 내보내는 일을 주로 했습니다."],
  ["torch_ahn", "ahn_torch", "찾음", "AI", "의료, 데이터", "PyTorch, Python", "작은 데이터로 모델을 학습시키는 방법을 공부합니다.", ["손글씨 처방전 읽기", "AI", "글자 영역을 먼저 찾고 읽는 두 단계로 나눴습니다."]],
  ["kafka_song", "song_kafka", "찾음", "백엔드, 데이터", "금융, 데이터", "Kafka, Java, Docker", "로그를 모아서 흘려보내는 구조에 관심이 있습니다."],
  ["kube_hong", "hong_kube", "있음", "인프라", "클라우드", "Kubernetes, Docker, AWS", "무중단 배포를 직접 해 보고 있습니다."],
  ["unity_gang", null, "찾음", "게임", "게임, 교육", "Unity, C++", "퍼즐 게임의 규칙을 만드는 일을 좋아합니다.", ["거울 미로", "게임", "빛이 꺾이는 규칙으로 서른 단계를 만들었습니다."]],
  ["go_hwang", "hwang_go", "찾음", "백엔드", "클라우드, 금융", "Go, Redis, PostgreSQL", "느린 곳을 찾아 숫자로 고치는 일을 좋아합니다."],
  ["pixel_woo", null, "찾음", "디자인, 게임", "게임", "Figma, Phaser", "도트 캐릭터와 타일을 그립니다."],
  ["ux_chae", "chae_ux", "찾음", "디자인, 기획", "복지, 교육", "Figma", "어르신도 쓰기 쉬운 화면을 고민합니다.", ["큰 글씨 병원 예약", "디자인", "다섯 명에게 써 보게 하고 단계를 일곱에서 셋으로 줄였습니다."]],
  ["plan_do", "do_plan", "찾음", "기획", "커머스, 여행", "Figma", "인터뷰를 하고 문제를 한 문장으로 줄이는 일을 합니다."],
  ["sql_yang", "yang_sql", "찾음", "데이터, 백엔드", "커머스", "MySQL, Python", "느린 쿼리의 실행 계획을 읽는 일을 좋아합니다."],
  ["django_bok", "bok_django", "찾음", "백엔드", "교육", "Django, PostgreSQL, Docker", "API 문서를 먼저 쓰고 시작합니다."],
  ["elastic_pyo", "pyo_elastic", "찾음", "데이터, 백엔드", "추천, 콘텐츠", "Elasticsearch, Java", "한국어 검색 품질을 높이는 일에 관심이 있습니다."],
  ["redis_ma", "ma_redis", "있음", "백엔드", "예약, 커머스", "Redis, Spring, MySQL", "재고가 어긋나지 않는 구조를 공부합니다."],
  ["css_geum", null, "찾음", "프론트엔드, 디자인", "콘텐츠", "Vue, JavaScript, Figma", "작은 움직임으로 화면을 살리는 일을 좋아합니다."],
  ["test_ok", "ok_test", "찾음", "백엔드", "금융", "Java, Spring, Docker", "시험 코드부터 쓰는 습관을 들이는 중입니다."],
  ["vision_noh", "noh_vision", "찾음", "AI", "제조, 안전", "PyTorch, C++, Python", "카메라 영상에서 물체를 찾는 일을 했습니다.", ["안전모 확인", "AI", "어두운 사진을 늘려 학습해 놓치는 경우를 줄였습니다."]],
  ["nlp_seol", "seol_nlp", "찾음", "AI, 데이터", "교육, 콘텐츠", "PyTorch, FastAPI", "긴 글을 짧게 줄이는 모델을 만들어 봤습니다."],
  ["embed_gil", null, "찾음", "임베디드", "환경, 제조", "C++, Python", "센서 값을 모아 보내는 장치를 만듭니다.", ["화분 물 주기", "임베디드", "흙이 마르면 물을 주고 기록을 남깁니다."]],
  ["cloud_tak", "tak_cloud", "찾음", "인프라", "클라우드", "AWS, Kubernetes, Go", "비용이 적게 드는 구조를 찾는 일을 좋아합니다."],
  ["ts_maeng", "maeng_ts", "찾음", "프론트엔드, 백엔드", "소셜, 교육", "TypeScript, Node.js, React", "앞뒤를 모두 조금씩 다룹니다."],
  ["map_ji", "ji_map", "찾음", "프론트엔드", "여행, 환경", "React, JavaScript", "지도 위에 많은 점을 그리는 화면을 만들었습니다.", ["빈 주차 자리", "프론트엔드", "점 이만 개를 묶어서 끊김 없이 움직이게 했습니다."]],
  ["sound_byun", null, "쉼", "게임, 모바일", "콘텐츠", "Unity, Swift", "지금은 개인 작업에 집중하고 있습니다."],
  ["sec_eom", "eom_sec", "찾음", "백엔드, 인프라", "금융, 안전", "Spring, Docker, AWS", "로그인과 권한을 꼼꼼히 다루고 싶습니다."],
  ["batch_cheon", "cheon_batch", "찾음", "데이터", "데이터, 커머스", "Python, Kafka, PostgreSQL", "매일 밤 도는 집계 작업을 만들었습니다."],
  ["chart_bang", "bang_chart", "찾음", "프론트엔드, 데이터", "데이터, 금융", "Vue, Python", "숫자를 그림으로 바꾸는 일을 좋아합니다."],
  ["game_pi", "pi_game", "있음", "게임", "게임", "Phaser, TypeScript, Node.js", "여럿이 함께 움직이는 게임을 만들고 있습니다."],
  ["docs_ham", "ham_docs", "찾음", "기획, 프론트엔드", "교육", "Vue, Figma", "회의록과 일정 정리를 맡는 편입니다."],
  ["agent_wi", "wi_agent", "찾음", "AI, 백엔드", "교육, 콘텐츠", "Python, FastAPI, Elasticsearch", "문서를 찾아서 답하는 챗봇을 만들어 봤습니다.", ["규정집 도우미", "AI", "답과 함께 근거 문단을 보여 주게 했습니다."]],
  ["rec_jeon", "jeon_rec", "찾음", "AI, 데이터", "추천, 커머스", "Python, PyTorch, Redis", "처음 온 사람에게 무엇을 보여 줄지 고민합니다."],
  ["health_mo", null, "찾음", "모바일, 기획", "건강, 의료", "Flutter", "걸음 수를 겨루는 앱을 기획했습니다."],
  ["eco_sa", "sa_eco", "찾음", "백엔드, 기획", "환경", "Django, Python", "분리배출을 돕는 서비스를 만들고 싶습니다."],
  ["pay_in", "in_pay", "찾음", "백엔드", "금융, 커머스", "Spring, Kafka, MySQL", "결제가 두 번 되지 않게 막는 일을 공부합니다."],
  ["mono_pyeon", "pyeon_mono", "쉼", "프론트엔드", "커머스", "Next.js, TypeScript", "이번 학기는 자격증 공부를 합니다."],
  ["iot_kook", "kook_iot", "찾음", "임베디드, 백엔드", "제조, 안전", "C++, Node.js, MongoDB", "장치와 서버를 잇는 일을 합니다."],
  ["motion_ye", null, "찾음", "디자인", "콘텐츠, 게임", "Figma, Unity", "버튼 하나에도 움직임을 넣는 편입니다."],
  ["lead_seon", "seon_lead", "있음", "백엔드, 기획", "소셜", "Java, Spring, Redis", "일정을 작게 나누고 매일 맞추는 방식을 씁니다."],
  ["fresh_ban", "ban_fresh", "찾음", "프론트엔드", "생활", "React, JavaScript", "첫 프로젝트입니다. 맡은 일은 끝까지 하겠습니다."],
];

const listed = (words: string) => words.split(", ");

const projectOf = (nickname: string, [title, role, description]: NonNullable<Row[7]>): Project => ({
  id: `w-${nickname}`,
  title,
  description,
  role,
  url: `https://example.com/${nickname}`,
  started_on: "2026-09-01",
  ended_on: "2026-10-20",
});

export const STUDENTS = ROWS.map(([nickname, mattermost_username, state, roles, domains, technologies, introduction, project]): StudentDetail => ({
  user_id: nickname,
  nickname,
  mattermost_username,
  participation_status: STATES[state],
  desired_roles: listed(roles),
  interest_domains: listed(domains),
  technologies: listed(technologies).map((name) => ({ id: name, name })),
  introduction,
  projects: project ? [projectOf(nickname, project)] : [],
  github: null,
}));

export const SAMPLE_TECHNOLOGIES = [...new Set(STUDENTS.flatMap(({ technologies }) => technologies.map(({ name }) => name)))]
  .sort((a, b) => a.localeCompare(b, "en"))
  .map((name) => ({ id: name, name }));
