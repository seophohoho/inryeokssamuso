import { browse } from './browse.js';
import { studentDetail } from './students.js';
import { api, TECHNOLOGIES } from './sample.js';
import { button, callName, choices, day, h, icon, isMe, row, seal, seats, tag, tagBox, tags } from './ui.js';

const TITLE = '팀원 모집 게시판';
const STATUS = { OPEN: '모집 중', CLOSED: '마감' };
const ANSWER = { PENDING: '대기 중', ACCEPTED: '수락함', REJECTED: '거절함' };

export const anyPost = () => ({ keyword: '', role: '', status: 'OPEN', technology_ids: [], contest_id: null, sort: 'latest', page: 1 });

const state = post => h('p', { class: 'state' }, h('b', {}, STATUS[post.status]), seats(post));
const look = post => (post.status === 'CLOSED' ? 'old' : '');
const person = (board, user) => button(callName(user), 'link', () => board.go(studentDetail, user.user_id));

export async function postList(board, search = board.remember('posts', anyPost)) {
  const roles = await api.postRoles();
  const contest = search.contest_id && await api.contest(search.contest_id);
  const body = await browse({
    search,
    fresh: anyPost,
    hint: '제목이나 설명으로 찾기',
    filters: set => [
      choices('직무', [['', '모든 직무'], ...roles.map(role => [role, role])], search.role, value => set('role', value)),
      choices('모집 상태', Object.entries(STATUS), search.status, value => set('status', value)),
    ],
    sorts: [['latest', '최신순'], ['relevance', '관련도순']],
    chips: set => (search.contest_id ? [tag(`공모전: ${contest.source_title}`, () => set('contest_id', null))] : []),
    load: api.posts,
    none: '조건에 맞는 모집글이 없습니다.',
    card: post => h('li', { class: `notice paper ${look(post)}` },
      h('h2', {}, button(post.title, 'open', () => board.go(postDetail, post.id))),
      state(post),
      h('p', {}, post.roles.join(', ')),
      post.technologies.length > 0 && tags(post.technologies.map(t => t.name)),
      h('p', { class: 'by' }, callName(post.author), h('time', {}, day(post.created_at)))),
    action: button([icon('plus'), '모집글 쓰기'], 'red', () => board.go(postForm, null, search.contest_id)),
  });
  return { name: 'list', title: TITLE, body };
}

export async function postDetail(board, id) {
  const post = await api.post(id);
  const mine = isMe(post.author);
  const [requests, proposals] = mine ? await Promise.all([api.requests(id), api.proposals(id)]) : [];
  return {
    name: 'detail',
    title: TITLE,
    body: [
      h('article', { class: `sheet paper ${look(post)}` },
        h('h2', {}, post.title),
        state(post),
        h('p', { class: 'text' }, post.description || '설명이 없습니다.'),
        h('dl', {},
          row('작성자', person(board, post.author)),
          row('올린 날', day(post.created_at)),
          post.roles.length > 0 && row('직무', post.roles.join(', ')),
          post.technologies.length > 0 && row('기술', tags(post.technologies.map(t => t.name))),
          post.contest && row('공모전', post.contest.source_title)),
        mine && controls(board, post)),
      h('aside', {}, mine ? [received(board, post, requests), invited(board, post, proposals)] : joining(board, post)),
    ],
  };
}

function controls(board, post) {
  const closing = post.status === 'OPEN';
  const remove = button('삭제', 'wood', () => {
    if (remove.armed) {
      board.act(() => api.removePost(post.id), '모집글을 떼어 냈습니다.', () => board.back());
      return;
    }
    remove.armed = true;
    remove.textContent = '한 번 더 누르면 삭제';
    remove.className = 'red';
  });
  remove.addEventListener('blur', () => {
    remove.armed = false;
    remove.textContent = '삭제';
    remove.className = 'wood';
  });
  return h('div', { class: 'buttons' },
    button('수정', 'wood', () => board.go(postForm, post)),
    button(closing ? '마감' : '다시 모집', 'wood', () => board.act(() => api.setPostStatus(post.id, closing ? 'CLOSED' : 'OPEN'), closing ? '모집을 마감했습니다.' : '다시 모집합니다.')),
    remove);
}

function joining(board, post) {
  const sent = post.my_join_request;
  const author = post.author.nickname;
  if (sent) {
    const [title, text] = {
      PENDING: ['요청을 보냈습니다', `${author}님의 답을 기다리는 중입니다.`],
      ACCEPTED: ['함께하게 되었습니다', `${author}님이 요청을 수락했습니다.`],
      REJECTED: ['이번에는 함께하지 못합니다', `${author}님이 요청을 거절했습니다.`],
    }[sent.status];
    return h('section', { class: 'paper b sealed' }, seal(), h('h3', {}, title), h('p', {}, text),
      sent.status === 'PENDING' && button('요청 취소', 'wood', () => board.act(() => api.cancelRequest(sent.id), '요청을 취소했습니다.')));
  }
  if (post.status === 'CLOSED') {
    return h('section', { class: 'paper old' }, h('h3', {}, '마감된 모집글입니다'), h('p', {}, '새 요청을 보낼 수 없습니다.'));
  }
  const message = h('textarea', { id: 'join-message', rows: 5, placeholder: '해 본 일과 맡고 싶은 일을 적어 보세요.', oninput: () => { board.dirty = message.value !== ''; } });
  return h('form', {
    class: 'paper b',
    onsubmit: event => {
      event.preventDefault();
      board.act(() => api.sendRequest(post.id, message.value), '참여 요청을 보냈습니다.');
    },
  },
    h('h3', {}, '참여 요청'),
    post.accepted_count >= post.headcount && h('p', {}, '지금은 자리가 찼지만 요청은 보낼 수 있습니다.'),
    h('label', { for: 'join-message' }, '메시지 (선택)'),
    message,
    h('button', { class: 'red' }, '참여 요청 보내기'));
}

function received(board, post, requests) {
  const full = post.accepted_count >= post.headcount;
  const blocked = post.status === 'CLOSED' ? '마감한 글이라 수락할 수 없습니다.' : full ? '자리가 차서 더 수락할 수 없습니다.' : '';
  const answer = (request, status, done) => board.act(() => api.answerRequest(request.id, status), `${request.applicant.nickname}님의 요청을 ${done}`);
  return h('section', { class: 'paper b' },
    h('h3', {}, '받은 요청'),
    blocked && requests.some(r => r.status === 'PENDING') && h('p', {}, blocked),
    requests.length ? h('ul', { class: 'people' }, requests.map(request => h('li', {},
      person(board, request.applicant),
      request.status !== 'PENDING' && h('span', {}, ANSWER[request.status]),
      request.message && h('p', {}, request.message),
      request.status === 'PENDING' && h('div', { class: 'buttons' },
        button('수락', 'wood', () => answer(request, 'ACCEPTED', '수락했습니다.'), { disabled: Boolean(blocked) }),
        button('거절', 'wood', () => answer(request, 'REJECTED', '거절했습니다.')))))) : h('p', {}, '아직 받은 요청이 없습니다.'));
}

function invited(board, post, proposals) {
  return h('section', { class: 'paper' },
    h('h3', {}, '제안한 교육생'),
    proposals.length ? h('ul', { class: 'people' }, proposals.map(proposal => h('li', {},
      person(board, proposal.invitee),
      h('span', {}, ANSWER[proposal.status]),
      proposal.message && h('p', {}, proposal.message),
      proposal.status === 'PENDING' && h('div', { class: 'buttons' },
        button('제안 취소', 'wood', () => board.act(() => api.cancelProposal(proposal.id), '제안을 취소했습니다.')))))) : h('p', {}, '아직 보낸 제안이 없습니다.'));
}

export async function postForm(board, post, contestId = null) {
  const [known, contests] = await Promise.all([api.postRoles(), api.contests({ size: 100 })]);
  const roles = [...post?.roles ?? []];
  const skills = (post?.technologies ?? []).map(t => t.name);
  const title = h('input', { id: 'post-title', maxlength: 100, placeholder: '예: 교육 데이터 서비스 프론트 구합니다', 'aria-describedby': 'title-wrong' });
  const text = h('textarea', { id: 'post-text', rows: 5, placeholder: '무엇을 만드는지, 어떤 사람을 찾는지 적어 주세요.' });
  const count = h('input', { id: 'post-headcount', type: 'number', min: 1, inputmode: 'numeric', 'aria-describedby': 'headcount-wrong' });
  const contest = h('select', { id: 'post-contest' }, h('option', { value: '' }, '선택 안 함'), contests.items.map(c => h('option', { value: c.id }, c.source_title)));
  title.value = post?.title ?? '';
  text.value = post?.description ?? '';
  count.value = post?.headcount ?? 2;
  contest.value = post?.contest?.id ?? contestId ?? '';
  const step = by => () => {
    count.value = Math.max(1, (parseInt(count.value, 10) || 0) + by);
    board.dirty = true;
  };
  const roleBox = tagBox({ id: 'post-roles', values: roles, known, hint: '적고 Enter' });
  const skillBox = tagBox({ id: 'post-skills', values: skills, known: TECHNOLOGIES.map(t => t.name), strict: true, hint: '이름으로 찾기' });
  const inputs = { title, headcount: count };
  const wrong = { title: h('p', { class: 'wrong', id: 'title-wrong' }), headcount: h('p', { class: 'wrong', id: 'headcount-wrong' }) };
  const part = (name, target, ...nodes) => h('div', { class: 'part' }, h('label', { for: target }, name), nodes);

  const submit = async event => {
    event.preventDefault();
    for (const key of Object.keys(wrong)) {
      wrong[key].textContent = '';
      inputs[key].removeAttribute('aria-invalid');
    }
    const unready = [roleBox, skillBox].filter(box => !box.commit());
    if (unready.length) {
      unready[0].input.focus();
      return;
    }
    const input = {
      title: title.value,
      description: text.value,
      headcount: Number(count.value),
      roles,
      technology_ids: TECHNOLOGIES.filter(t => skills.includes(t.name)).map(t => t.id),
      contest_id: contest.value || null,
    };
    try {
      if (post) {
        await api.updatePost(post.id, input);
        await board.back();
      } else {
        const made = await api.createPost(input);
        await board.replace(postDetail, made.id);
      }
      board.say(post ? '모집글을 고쳤습니다.' : '모집글을 게시판에 붙였습니다.');
    } catch (error) {
      if (!error.code) throw error;
      const bad = Object.keys(error.fields ?? {}).filter(key => wrong[key]);
      for (const key of bad) {
        wrong[key].textContent = error.fields[key][0];
        inputs[key].setAttribute('aria-invalid', 'true');
      }
      if (bad.length) inputs[bad[0]].focus();
      else board.say(error.message);
    }
  };

  return {
    name: 'write',
    title: TITLE,
    body: [h('form', { class: 'sheet paper', novalidate: true, onsubmit: submit, oninput: () => { board.dirty = true; } },
      h('h2', {}, post ? '모집글 수정' : '모집글 쓰기'),
      part('제목', 'post-title', title, wrong.title),
      part('설명', 'post-text', text),
      h('div', { class: 'pair' },
        part('모집 인원', 'post-headcount', h('div', { class: 'stepper' },
          button(icon('less'), 'bare', step(-1), { 'aria-label': '한 명 줄이기' }),
          count,
          button(icon('more'), 'bare', step(1), { 'aria-label': '한 명 늘리기' })), wrong.headcount),
        part('공모전', 'post-contest', contest)),
      h('div', { class: 'pair' },
        part('직무', 'post-roles', roleBox.node),
        part('기술', 'post-skills', skillBox.node)),
      h('div', { class: 'buttons' },
        h('button', { class: 'red' }, post ? '고치기' : '게시판에 붙이기'),
        button('취소', 'wood', () => board.back())))],
  };
}
