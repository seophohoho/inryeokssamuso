import { browse } from './browse.js';
import { postDetail, postForm } from './posts.js';
import { api } from './sample.js';
import { button, callName, choices, h, isMe, row, seal, tags } from './ui.js';

const TITLE = '교육생 목록 게시판';
const JOINING = { SEEKING: '팀 구하는 중', IN_TEAM: '팀 있음', NOT_SEEKING: '구하지 않음' };

const anyStudent = () => ({ keyword: '', desired_role: '', participation_status: 'SEEKING', interest_domain: '', technology_ids: [], sort: 'latest', page: 1 });

const look = student => (student.participation_status === 'SEEKING' ? '' : 'old');
const state = student => h('p', { class: 'state' }, h('b', {}, JOINING[student.participation_status]));
const options = (all, names) => [['', all], ...names.map(name => [name, name])];

export async function studentList(board, search = board.remember('students', anyStudent)) {
  const { roles, domains } = await api.studentWords();
  const body = await browse({
    search,
    fresh: anyStudent,
    hint: '닉네임, 소개, 프로젝트로 찾기',
    filters: set => [
      choices('직무', options('모든 직무', roles), search.desired_role, value => set('desired_role', value)),
      choices('참여 상태', [['', '모든 상태'], ...Object.entries(JOINING)], search.participation_status, value => set('participation_status', value)),
      choices('관심 분야', options('모든 분야', domains), search.interest_domain, value => set('interest_domain', value)),
    ],
    sorts: [['latest', '최신순'], ['relevance', '관련도순']],
    load: api.students,
    none: '조건에 맞는 교육생이 없습니다.',
    card: student => h('li', { class: `notice paper ${look(student)}` },
      h('h2', {}, button(callName(student), 'open', () => board.go(studentDetail, student.user_id))),
      state(student),
      h('dl', {}, row('직무', student.desired_roles.join(', ') || '-'), row('관심', student.interest_domains.join(', ') || '-')),
      student.technologies.length > 0 && tags(student.technologies.map(t => t.name))),
  });
  return { name: 'list students', title: TITLE, body };
}

export async function studentDetail(board, id, sent = null) {
  const student = await api.student(id);
  const { github, projects } = student;
  return {
    name: 'detail',
    title: TITLE,
    body: [
      h('article', { class: `sheet paper ${look(student)}` },
        h('h2', {}, callName(student)),
        state(student),
        h('p', { class: 'text' }, student.introduction ?? '소개가 없습니다.'),
        h('dl', {},
          row('Mattermost', student.mattermost_username ?? '-'),
          row('희망 직무', student.desired_roles.join(', ') || '-'),
          row('관심 분야', student.interest_domains.join(', ') || '-'),
          student.technologies.length > 0 && row('기술', tags(student.technologies.map(t => t.name))),
          github && row('GitHub', `저장소 ${github.repositories.length}개, 최근 1년 기여 ${github.total_contributions}회`)),
        projects.length > 0 && [h('h3', {}, '프로젝트 경험'), h('ul', { class: 'works' }, projects.map(work))]),
      !isMe(student) && h('aside', {}, sent ? proposed(board, student, sent) : await proposing(board, student)),
    ],
  };
}

const work = ({ title, description, role, url, started_on: from, ended_on: to }) => h('li', {},
  h('b', {}, title),
  h('span', {}, [role, from && `${from} ~ ${to ?? ''}`.trim()].filter(Boolean).join(' · ')),
  h('p', {}, description),
  url && h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, '저장소 보기'));

function proposed(board, student, sent) {
  return h('section', { class: 'paper b sealed' },
    seal(),
    h('h3', {}, '합류를 제안했습니다'),
    h('p', {}, `${student.nickname}님의 답을 기다리는 중입니다.`),
    h('div', { class: 'buttons' },
      button('모집글 보기', 'wood', () => board.go(postDetail, sent.post.id)),
      button('제안 취소', 'wood', () => board.act(() => api.cancelProposal(sent.id), '제안을 취소했습니다.', () => board.replace(studentDetail, student.user_id)))));
}

async function proposing(board, student) {
  const { items } = await api.myPosts({ status: 'OPEN', size: 100 });
  if (!items.length) {
    return h('section', { class: 'paper b' },
      h('h3', {}, '합류 제안'),
      h('p', {}, '모집 중인 내 모집글이 있어야 제안할 수 있습니다.'),
      button('모집글 쓰기', 'red', () => board.go(postForm, null)));
  }
  const post = h('select', { id: 'offer-post' }, items.map(p => h('option', { value: p.id }, p.title)));
  const message = h('textarea', { id: 'offer-message', rows: 4, placeholder: '왜 함께하고 싶은지 적어 보세요.', oninput: () => { board.dirty = message.value !== ''; } });
  return h('form', {
    class: 'paper b',
    onsubmit: async event => {
      event.preventDefault();
      let made;
      await board.act(async () => { made = await api.sendProposal(post.value, student.user_id, message.value); }, '합류를 제안했습니다.', () => board.replace(studentDetail, student.user_id, made));
    },
  },
    h('h3', {}, '합류 제안'),
    student.participation_status !== 'SEEKING' && h('p', {}, '지금은 팀을 구하는 중이 아닙니다.'),
    h('label', { for: 'offer-post' }, '내 모집글'),
    post,
    h('label', { for: 'offer-message' }, '메시지 (선택)'),
    message,
    h('button', { class: 'red' }, '합류 제안 보내기'));
}
