import { browse } from './browse.js';
import { anyPost, postForm, postList } from './posts.js';
import { api } from './sample.js';
import { button, choices, day, h, row, tags, toggle } from './ui.js';

const TITLE = '공모전 게시판';
const KIND = { CONTEST: '공모전', HACKATHON: '해커톤', EVENT: '행사', OTHER: '기타' };

const anyContest = () => ({ keyword: '', kind: '', dev_only: true, open_only: false, sort: 'latest', page: 1 });

function phase({ apply_starts_on: from, apply_ends_on: to }) {
  const today = day(new Date());
  if (to && to < today) return '접수 마감';
  if (from && from > today) return '접수 전';
  return from || to ? '접수 중' : '';
}

const period = ({ apply_starts_on: from, apply_ends_on: to }) => (from || to ? `${from ?? ''} ~ ${to ?? ''}`.trim() : '-');
const look = contest => (phase(contest) === '접수 마감' ? 'old' : '');
const state = contest => h('p', { class: 'state' }, h('b', {}, KIND[contest.kind] ?? '-'), phase(contest));
const recruit = (board, contest, style) => button('이 공모전으로 모집글 쓰기', style, () => board.go(postForm, null, contest.id));

export async function contestList(board, search = board.remember('contests', anyContest)) {
  const body = await browse({
    search,
    fresh: anyContest,
    hint: '제목이나 요약으로 찾기',
    filters: set => [
      choices('종류', [['', '모든 종류'], ...Object.entries(KIND)], search.kind, value => set('kind', value)),
      toggle('개발 관련만', search.dev_only, value => set('dev_only', value)),
      toggle('접수 중만', search.open_only, value => set('open_only', value)),
    ],
    sorts: [['latest', '최신순'], ['deadline', '마감 빠른 순']],
    load: api.contests,
    none: '조건에 맞는 공모전이 없습니다.',
    card: contest => h('li', { class: `notice paper ${look(contest)}` },
      h('h2', {}, button(contest.source_title, 'open', () => board.go(contestDetail, contest.id))),
      state(contest),
      h('p', { class: 'brief' }, contest.summary ?? '-'),
      h('dl', {}, row('주최', contest.organizer ?? '-'), row('접수', period(contest))),
      recruit(board, contest, 'wood')),
  });
  return { name: 'list contests', title: TITLE, body };
}

export async function contestDetail(board, id) {
  const contest = await api.contest(id);
  const { total } = await api.posts({ ...anyPost(), contest_id: id, size: 1 });
  return {
    name: 'detail',
    title: TITLE,
    body: [
      h('article', { class: `sheet paper ${look(contest)}` },
        h('h2', {}, contest.source_title),
        state(contest),
        h('p', { class: 'text' }, contest.summary ?? contest.source_description ?? '설명이 없습니다.'),
        h('dl', {},
          row('주최', contest.organizer ?? '-'),
          row('접수', period(contest)),
          row('참가 조건', contest.eligibility ?? '-'),
          contest.technologies.length > 0 && row('기술', tags(contest.technologies.map(t => t.name))),
          row('원문', h('a', { href: contest.source_url, target: '_blank', rel: 'noopener noreferrer' }, '새 창에서 보기')))),
      h('aside', {}, h('section', { class: 'paper b' },
        h('h3', {}, '팀 모으기'),
        h('p', {}, total ? `이 공모전으로 모집 중인 팀이 ${total}곳 있습니다.` : '아직 이 공모전으로 모집하는 팀이 없습니다.'),
        total > 0 && button('모집글 보기', 'wood wide', () => board.go(postList, { ...anyPost(), contest_id: id })),
        recruit(board, contest, 'red'))),
    ],
  };
}
