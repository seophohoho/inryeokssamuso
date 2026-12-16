export const ME = { user_id: 'me', nickname: 'api_kim', mattermost_username: 'kim_backend' };

const person = (nickname, mattermost_username = null) => ({ user_id: nickname, nickname, mattermost_username });
const named = (...names) => names.map(name => ({ id: name, name }));

export const TECHNOLOGIES = named('Django', 'Docker', 'Elasticsearch', 'Figma', 'Java', 'JavaScript', 'Phaser', 'PostgreSQL', 'Python', 'React', 'Redis', 'Spring', 'TypeScript', 'Vue');

const contests = [
  {
    id: 'edu', source_title: '교육 데이터 해커톤', kind: 'HACKATHON', is_dev_related: true, summary: '교육 데이터를 분석하는 해커톤입니다.',
    organizer: null, apply_starts_on: '2026-12-20', apply_ends_on: '2027-01-10', eligibility: null, technologies: [], source_published_at: '2026-12-04T15:08:40+09:00',
  },
  {
    id: 'city', source_title: '공공 데이터 활용 공모전', kind: 'CONTEST', is_dev_related: true, summary: '공공 데이터로 생활의 불편을 푸는 서비스를 만듭니다.',
    organizer: '견본 주최 기관', apply_starts_on: '2026-12-01', apply_ends_on: '2026-12-28', eligibility: '팀당 4명까지', technologies: named('Python', 'Elasticsearch'), source_published_at: '2026-12-02T10:00:00+09:00',
  },
  {
    id: 'open', source_title: '오픈소스 첫 기여 모임', kind: 'EVENT', is_dev_related: true, summary: '처음 기여하는 사람끼리 모여 하루 동안 고칠 거리를 찾습니다.',
    organizer: null, apply_starts_on: null, apply_ends_on: null, eligibility: null, technologies: [], source_published_at: '2026-12-09T09:30:00+09:00',
  },
  {
    id: 'game', source_title: '웹 게임 만들기 대회', kind: 'CONTEST', is_dev_related: true, summary: '브라우저에서 바로 즐기는 게임을 4주 동안 만듭니다.',
    organizer: '견본 주최 기관', apply_starts_on: '2026-12-10', apply_ends_on: '2027-01-31', eligibility: null, technologies: named('JavaScript', 'Phaser'), source_published_at: '2026-12-11T14:00:00+09:00',
  },
  {
    id: 'old', source_title: '접근성 아이디어 공모전', kind: 'CONTEST', is_dev_related: true, summary: '누구나 쓸 수 있는 화면을 제안합니다.',
    organizer: '견본 주최 기관', apply_starts_on: '2026-11-01', apply_ends_on: '2026-11-30', eligibility: null, technologies: named('Figma'), source_published_at: '2026-11-01T09:00:00+09:00',
  },
  {
    id: 'photo', source_title: '겨울 풍경 사진 공모전', kind: 'CONTEST', is_dev_related: false, summary: '겨울 풍경을 담은 사진을 모읍니다.',
    organizer: null, apply_starts_on: '2026-12-05', apply_ends_on: '2027-01-05', eligibility: null, technologies: [], source_published_at: '2026-12-05T09:00:00+09:00',
  },
].map(contest => ({ ...contest, source_url: `https://example.com/contests/${contest.id}`, source_category: null, source_description: null }));

const student = (nickname, mattermost_username, participation_status, desired_roles, interest_domains, techs, introduction, more = {}) => ({
  ...person(nickname, mattermost_username), participation_status, desired_roles, interest_domains, technologies: named(...techs), introduction, projects: [], github: null, ...more,
});

const students = [
  student('react_yoon', 'yoon_react', 'SEEKING', ['프론트엔드'], ['커머스', '교육'], ['React', 'TypeScript'], '화면 상태를 단순하게 나누는 일을 좋아합니다.', {
    projects: [{ id: 'w1', title: '중고 책 장터', description: '검색과 채팅 화면을 만들었습니다.', role: '프론트엔드', url: 'https://example.com/books', started_on: '2026-09-01', ended_on: '2026-10-20' }],
    github: { login: 'example-yoon', last_synced_at: '2026-12-15T03:00:00+09:00', total_contributions: 412, repositories: [{}, {}, {}, {}, {}, {}, {}] },
  }),
  student('phaser_seo', null, 'SEEKING', ['게임', '프론트엔드'], ['게임'], ['Phaser', 'JavaScript'], '브라우저 게임을 만듭니다. 도트 그림도 조금 그립니다.'),
  student('vue_lee', 'lee_front', 'SEEKING', ['프론트엔드'], ['교육', '데이터'], ['Vue', 'TypeScript'], '차트와 표가 많은 화면을 만들어 봤습니다.'),
  student('figma_han', null, 'SEEKING', ['디자인'], ['교육'], ['Figma'], '화면 흐름을 그리고 바로 시험해 보는 편입니다.'),
  student('data_choi', 'choi_data', 'SEEKING', ['데이터'], ['데이터', '추천'], ['Python', 'Elasticsearch'], '추천 결과를 숫자로 비교하는 일을 좋아합니다.'),
  student('java_moon', 'moon_java', 'SEEKING', ['백엔드'], ['금융'], ['Java', 'Spring', 'PostgreSQL'], null),
  student('infra_park', 'park_infra', 'SEEKING', ['인프라', '백엔드'], ['클라우드'], ['Docker', 'Redis'], '배포를 한 번에 끝내는 환경을 만듭니다.'),
  student('spring_oh', 'oh_spring', 'IN_TEAM', ['백엔드'], ['예약'], ['Java', 'Spring'], '동시에 몰리는 요청을 다루는 일에 관심이 있습니다.'),
  student(ME.nickname, ME.mattermost_username, 'IN_TEAM', ['백엔드'], ['교육', '데이터'], ['Django', 'Redis'], 'API 설계를 좋아합니다.', { user_id: ME.user_id }),
];

const posts = [
  {
    id: 'p1', title: '교육 데이터 서비스 프론트 구합니다', status: 'OPEN', headcount: 2, author: person('vue_lee', 'lee_front'),
    description: '학습 기록을 분석하는 서비스를 만듭니다.\n\n기획과 화면 초안은 나와 있습니다. 차트가 많은 화면이라 컴포넌트를 나누는 일에 관심 있는 분이면 좋겠습니다. 평일 저녁에 한 번, 주말에 한 번 모입니다.',
    roles: ['프론트엔드'], technologies: named('Vue', 'TypeScript'), contest_id: 'edu', joined: [], created_at: '2026-12-15T14:30:00+09:00',
  },
  {
    id: 'p2', title: '실시간 채팅 붙은 스터디 앱', status: 'OPEN', headcount: 3, author: ME,
    description: '같이 공부할 사람을 찾고 방에서 바로 이야기하는 앱입니다.\n\n서버는 제가 맡습니다. 화면과 디자인을 함께할 분을 찾습니다.',
    roles: ['프론트엔드', '디자인'], technologies: named('Django', 'Redis', 'Vue'), contest_id: null, joined: ['figma_han'], created_at: '2026-12-15T10:05:00+09:00',
  },
  {
    id: 'p3', title: '추천 모델 같이 만들 분', status: 'OPEN', headcount: 1, author: person('data_choi', 'choi_data'),
    description: '공개 데이터로 추천 모델을 만들고 검색에 붙여 봅니다. 결과를 숫자로 비교하는 일을 좋아하면 잘 맞습니다.',
    roles: ['데이터'], technologies: named('Python', 'Elasticsearch'), contest_id: 'city', joined: [], created_at: '2026-12-14T20:12:00+09:00',
  },
  {
    id: 'p4', title: '2학기 공통 프로젝트, 백엔드 한 자리 남았습니다', status: 'OPEN', headcount: 4, author: person('spring_oh', 'oh_spring'),
    description: '예약 서비스를 만듭니다. 동시에 예약이 몰리는 상황을 직접 재현하고 풀어 볼 계획입니다.',
    roles: ['백엔드'], technologies: named('Java', 'Spring', 'PostgreSQL'), contest_id: null, joined: ['react_yoon', 'infra_park', 'java_moon'], created_at: '2026-12-13T18:40:00+09:00',
  },
  {
    id: 'p5', title: '2D 웹 게임, 맵을 그려 줄 분', status: 'OPEN', headcount: 2, author: person('phaser_seo'),
    description: '브라우저에서 바로 들어오는 작은 게임입니다. 도트 그림을 그려 본 적이 있으면 좋습니다.',
    roles: ['디자인', '게임'], technologies: named('Phaser', 'JavaScript'), contest_id: null, joined: [], created_at: '2026-12-12T09:20:00+09:00',
  },
  {
    id: 'p6', title: '배포 자동화 맡아 줄 분', status: 'CLOSED', headcount: 1, author: person('react_yoon', 'yoon_react'),
    description: '테스트와 배포를 한 번에 돌리는 환경을 만듭니다.',
    roles: ['인프라'], technologies: named('Docker'), contest_id: null, joined: ['infra_park'], created_at: '2026-12-10T16:00:00+09:00',
  },
];

const requests = [
  { id: 'r1', post_id: 'p2', status: 'PENDING', message: '화면 전환이 많은 앱을 만들어 본 적이 있습니다. 같이하고 싶습니다.', applicant: person('vue_lee', 'lee_front') },
  { id: 'r2', post_id: 'p2', status: 'PENDING', message: null, applicant: person('react_yoon', 'yoon_react') },
  { id: 'r3', post_id: 'p2', status: 'ACCEPTED', message: '디자인으로 참여합니다.', applicant: person('figma_han') },
];

const proposals = [
  { id: 's1', post_id: 'p2', status: 'PENDING', message: '함께하실래요?', invitee: person('phaser_seo') },
];

let next = 100;

const fail = (code, message, fields) => { throw { code, message, fields }; };
const copy = value => structuredClone(value);
const words = values => [...new Set(values)].sort((a, b) => a.localeCompare(b, 'ko'));
const page = (items, { page: at = 1, size = 20 }) => ({ items: copy(items.slice((at - 1) * size, at * size)), total: items.length });
const knows = (item, ids = []) => ids.every(id => item.technologies.some(t => t.id === id));

function ranked(items, { keyword, sort }, title, stamp) {
  const word = keyword.toLowerCase();
  const inTitle = item => item[title].toLowerCase().includes(word);
  return items.sort((a, b) => (sort === 'relevance' && word ? inTitle(b) - inTitle(a) : 0) || stamp(b) - stamp(a));
}
const mine = post => post.author.user_id === ME.user_id;

function find(id) {
  return posts.find(p => p.id === id && !p.deleted) ?? fail('NOT_FOUND', '모집글이 없습니다.');
}

function owned(id) {
  const post = find(id);
  return mine(post) ? post : fail('FORBIDDEN', '작성자만 할 수 있습니다.');
}

function shown(post) {
  const { joined, deleted, contest_id, ...rest } = post;
  const request = requests.findLast(r => r.post_id === post.id && r.applicant.user_id === ME.user_id && r.status !== 'CANCELED');
  return copy({
    ...rest,
    accepted_count: joined.length,
    contest: contests.find(c => c.id === contest_id) ?? null,
    contest_id,
    my_join_request: request ? { id: request.id, status: request.status } : null,
  });
}

function check({ title, headcount }, accepted = 0) {
  const fields = {};
  if (!title.trim()) fields.title = ['제목을 적어 주세요.'];
  else if (title.length > 100) fields.title = ['제목은 100자까지 적을 수 있습니다.'];
  if (!Number.isInteger(headcount) || headcount < 1) fields.headcount = ['1명 이상이어야 합니다.'];
  if (Object.keys(fields).length) fail('VALIDATION_ERROR', '빠진 곳이 있습니다.', fields);
  if (headcount < accepted) {
    const message = `이미 ${accepted}명을 수락했습니다. 그보다 적게 줄일 수 없습니다.`;
    fail('HEADCOUNT_BELOW_ACCEPTED', message, { headcount: [message] });
  }
}

const filled = ({ title, description, headcount, roles, technology_ids, contest_id }) => ({
  title: title.trim(),
  description,
  headcount,
  roles,
  technologies: TECHNOLOGIES.filter(t => technology_ids.includes(t.id)),
  contest_id,
});

export const api = {
  async posts(search) {
    const { keyword, role, status, technology_ids, contest_id } = search;
    const word = keyword.toLowerCase();
    const found = posts.filter(p => !p.deleted && p.status === status)
      .filter(p => !role || p.roles.includes(role))
      .filter(p => !contest_id || p.contest_id === contest_id)
      .filter(p => knows(p, technology_ids))
      .filter(p => `${p.title}\n${p.description}`.toLowerCase().includes(word));
    return page(ranked(found, search, 'title', p => Date.parse(p.created_at)).map(shown), search);
  },

  async postRoles() {
    return words(posts.filter(p => !p.deleted).flatMap(p => p.roles));
  },

  async post(id) {
    return shown(find(id));
  },

  async myPosts({ status, ...range }) {
    return page(posts.filter(p => !p.deleted && mine(p) && p.status === status).map(shown), range);
  },

  async createPost(input) {
    check(input);
    const post = { id: `p${next++}`, status: 'OPEN', author: ME, joined: [], created_at: new Date().toISOString(), ...filled(input) };
    posts.push(post);
    return shown(post);
  },

  async updatePost(id, input) {
    const post = owned(id);
    check(input, post.joined.length);
    return shown(Object.assign(post, filled(input)));
  },

  async setPostStatus(id, status) {
    return shown(Object.assign(owned(id), { status }));
  },

  async removePost(id) {
    owned(id).deleted = true;
  },

  async sendRequest(id, message) {
    const post = find(id);
    if (mine(post)) fail('OWN_POST', '내 모집글에는 요청할 수 없습니다.');
    if (post.status === 'CLOSED') fail('POST_CLOSED', '마감된 모집글입니다.');
    if (requests.some(r => r.post_id === id && r.applicant === ME && r.status === 'PENDING')) fail('DUPLICATE_REQUEST', '이미 대기 중인 요청이 있습니다.');
    requests.push({ id: `r${next++}`, post_id: id, status: 'PENDING', message: message.trim() || null, applicant: ME });
    return shown(post);
  },

  async cancelRequest(requestId) {
    const request = requests.find(r => r.id === requestId && r.applicant.user_id === ME.user_id) ?? fail('NOT_FOUND', '요청이 없습니다.');
    if (request.status !== 'PENDING') fail('ALREADY_RESPONDED', '이미 답을 받은 요청입니다.');
    request.status = 'CANCELED';
    return shown(find(request.post_id));
  },

  async requests(id) {
    owned(id);
    return copy(requests.filter(r => r.post_id === id && r.status !== 'CANCELED'));
  },

  async proposals(id) {
    owned(id);
    return copy(proposals.filter(s => s.post_id === id && s.status !== 'CANCELED'));
  },

  async answerRequest(id, status) {
    const request = requests.find(r => r.id === id) ?? fail('NOT_FOUND', '요청이 없습니다.');
    const post = find(request.post_id);
    if (status === 'ACCEPTED') {
      if (post.status === 'CLOSED') fail('POST_CLOSED', '마감된 모집글입니다.');
      if (post.joined.length >= post.headcount) fail('POST_FULL', '모집 인원이 가득 찼습니다.');
      post.joined.push(request.applicant.nickname);
    }
    request.status = status;
  },

  async sendProposal(postId, userId, message) {
    const post = owned(postId);
    const invitee = students.find(s => s.user_id === userId) ?? fail('NOT_FOUND', '교육생이 없습니다.');
    if (post.status === 'CLOSED') fail('POST_CLOSED', '마감된 모집글입니다.');
    if (post.joined.includes(invitee.nickname)) fail('ALREADY_MEMBER', '이미 팀원입니다.');
    if (proposals.some(s => s.post_id === postId && s.invitee.user_id === userId && s.status === 'PENDING')) fail('DUPLICATE_PROPOSAL', '이 모집글로 이미 제안했습니다. 답을 기다리는 중입니다.');
    const made = { id: `s${next++}`, post_id: postId, status: 'PENDING', message: message.trim() || null, invitee: person(invitee.nickname, invitee.mattermost_username) };
    proposals.push(made);
    return copy({ ...made, post: { id: post.id, title: post.title, status: post.status, is_deleted: false } });
  },

  async cancelProposal(id) {
    proposals.find(s => s.id === id).status = 'CANCELED';
  },

  async contests({ keyword = '', kind = '', dev_only = true, open_only = false, sort = 'latest', ...range }) {
    const today = new Date().toLocaleDateString('sv-SE', { timeZone: 'Asia/Seoul' });
    const found = contests
      .filter(c => !dev_only || c.is_dev_related)
      .filter(c => !kind || c.kind === kind)
      .filter(c => !open_only || (c.apply_ends_on && c.apply_ends_on >= today))
      .filter(c => `${c.source_title}\n${c.summary ?? ''}`.toLowerCase().includes(keyword.toLowerCase()))
      .sort((a, b) => (sort === 'deadline' ? (a.apply_ends_on ?? '9999').localeCompare(b.apply_ends_on ?? '9999') : Date.parse(b.source_published_at) - Date.parse(a.source_published_at)));
    return page(found, range);
  },

  async contest(id) {
    return copy(contests.find(c => c.id === id) ?? fail('NOT_FOUND', '공모전이 없습니다.'));
  },

  async students(search) {
    const { keyword, desired_role, participation_status, interest_domain, technology_ids } = search;
    const found = students
      .filter(s => !participation_status || s.participation_status === participation_status)
      .filter(s => !desired_role || s.desired_roles.includes(desired_role))
      .filter(s => !interest_domain || s.interest_domains.includes(interest_domain))
      .filter(s => knows(s, technology_ids))
      .filter(s => [s.nickname, s.introduction, ...s.projects.map(p => p.title)].join('\n').toLowerCase().includes(keyword.toLowerCase()));
    return page(ranked(found, search, 'nickname', s => -students.indexOf(s)), search);
  },

  async studentWords() {
    return { roles: words(students.flatMap(s => s.desired_roles)), domains: words(students.flatMap(s => s.interest_domains)) };
  },

  async student(id) {
    return copy(students.find(s => s.user_id === id) ?? fail('NOT_FOUND', '교육생이 없습니다.'));
  },
};
