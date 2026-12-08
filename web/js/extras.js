/* Read-only extras: Đảng viên chi bộ (member directory) and Lịch công tác (agenda). */
import { S } from './state.js';
import { api } from './api.js';
import { $, esc, toast } from './ui.js';
import { hdr } from './shared.js';

const p2 = n => String(n).padStart(2, '0');
const D = iso => { const d = new Date(iso); return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}`; };
const DT = iso => { const d = new Date(iso); return `${D(iso)} ${p2(d.getHours())}:${p2(d.getMinutes())}`; };
const DMY = v => v ? D(v) : '--';
const norm = s => (s || '').toLowerCase().replace(/đ/g, 'd').normalize('NFD').replace(/[̀-ͯ]/g, '');
const initials = n => n.trim().split(/\s+/).slice(-2).map(w => w[0]).join('').toUpperCase();

/* ---------------------------------------------------------------- members */
const mcard = m => `<button class="mem" data-act="openMember" data-id="${m.id}"><span class="av">${esc(initials(m.name))}</span>
  <span class="mi2"><b>${esc(m.name)}</b><small>${esc(m.position)}${m.member_type ? ' · ' + esc(m.member_type) : ''}</small><small>📞 ${esc(m.phone || '--')}</small></span><span class="ar">›</span></button>`;
const mlist = () => {
  const q = norm(S.mbq.trim()), rows = S.members.filter(m => !q || norm(m.name).includes(q));
  return rows.length ? rows.map(mcard).join('') : '<div style="text-align:center;padding:50px 20px;color:var(--muted)">Không tìm thấy đảng viên</div>';
};
function vMembers() {
  return hdr('Đảng viên chi bộ', { c: 1 }) + `<div class="msearch"><input id="mbq" placeholder="🔍 Tìm theo họ tên" value="${esc(S.mbq)}" autocomplete="off"></div>
    <div class="tot" style="margin:8px 14px 0">Tổng: ${S.members.length} đảng viên</div><div class="bwrap"><div class="body" style="padding:6px 0 30px" id="mlist2">${mlist()}</div></div>`;
}
const row = (k, v) => `<div style="display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-bottom:1px dashed var(--line);font-size:13.5px"><span style="color:var(--muted)">${esc(k)}</span><b style="text-align:right">${esc(v || '--')}</b></div>`;
function vMember() {
  const m = S.member;
  if (!m) return hdr('Thông tin đảng viên', { c: 1 }) + '<div class="spin">Đang tải…</div>';
  const p = m.profile;
  return hdr('Thông tin đảng viên', { c: 1 }) + `<div class="bwrap"><div class="body">
    <div class="sec" style="text-align:center"><span class="av big">${esc(initials(m.name))}</span><h3 style="margin-top:8px">${esc(m.name)}</h3><div style="color:var(--muted);font-size:13px">${esc(m.position)}</div></div>
    <div class="sec"><h4>Thông tin cá nhân</h4>${row('Giới tính', p.gender)}${row('Ngày sinh', DMY(p.dob))}${row('Dân tộc', p.ethnic)}${row('Số điện thoại', p.phone)}${row('Nghề nghiệp hiện nay', p.job_now)}</div>
    <div class="sec"><h4>Thông tin Đảng</h4>${row('Loại đảng viên', p.member_type)}${row('Chi bộ', p.branch)}${row('Chức vụ đảng', m.position)}${row('Ngày vào Đảng', DMY(p.join_date))}${row('Ngày chính thức', DMY(p.official_date))}</div></div></div>`;
}

/* ---------------------------------------------------------------- agenda */
const TYPE = { meeting: ['👥', 'Sinh hoạt chi bộ', 'openMeeting'], resolution: ['📖', 'Học tập nghị quyết', 'openRes'] };
const ST = { planned: ['Chưa diễn ra', 'wait'], ongoing: ['Đang diễn ra', 'go'], ended: ['Đã kết thúc', 'draft'] };
const aitem = i => `<div class="mc" data-act="${TYPE[i.type][2]}" data-id="${i.id}"><div class="mc-h"><b>${TYPE[i.type][0]} ${esc(i.title)}</b></div>
  <span class="chip ${ST[i.status][1]}">${ST[i.status][0]}</span> <span class="tag">${TYPE[i.type][1]}</span>
  <div class="l" style="margin-top:6px">🕒 ${DT(i.start_at)} → ${DT(i.end_at)}</div><div class="l">📍 ${esc(i.place || '--')}</div></div>`;
function vAgenda() {
  const sec = (title, st, empty) => {
    const rows = S.agenda.filter(i => i.status === st);
    return `<div class="agh">${title} <small>${rows.length}</small></div>${rows.length ? rows.map(aitem).join('') : `<div class="empty">${empty}</div>`}`;
  };
  return hdr('Lịch công tác', { c: 1 }) + `<div class="bwrap"><div class="body" style="padding:0 0 30px">
    ${sec('Đang diễn ra', 'ongoing', 'Không có hoạt động nào đang diễn ra')}${sec('Sắp tới', 'planned', 'Chưa có lịch sắp tới')}${sec('Đã kết thúc (14 ngày gần đây)', 'ended', 'Không có')}</div></div>`;
}

/* ---------------------------------------------------------------- setup */
export function setupExtras({ render }) {
  document.addEventListener('input', e => { if (e.target.id === 'mbq') { S.mbq = e.target.value; $('mlist2').innerHTML = mlist(); } });
  const acts = {
    async openMembers() { S.mbq = ''; S.members = await api.get('/members'); S.view = 'members'; render(); },
    async openMember(el) { S.member = await api.get('/members/' + el.dataset.id); S.view = 'member'; render(); },
    async openAgenda() { S.agenda = await api.get('/agenda'); S.view = 'agenda'; render(); },
  };
  return { views: { members: vMembers, member: vMember, agenda: vAgenda }, acts };
}
