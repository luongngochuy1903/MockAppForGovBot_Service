/* Sinh hoạt chi bộ — list (3 tabs), detail, absent / check-in, and the secretary's create / start / end / report. */
import { S } from './state.js';
import { api } from './api.js';
import { $, esc, fld, dlg, closeDlg, toast, showSheet, closeSheet } from './ui.js';
import { hdr } from './shared.js';

const TABS = ['Cấp ủy', 'Thường kỳ', 'Chuyên đề'];
const ST = { planned: ['Chưa diễn ra', 'wait'], ongoing: ['Đang diễn ra', 'go'], ended: ['Đã kết thúc', 'draft'] };
const isSec = () => !!S.me && S.me.role === 'secretary';
const p2 = n => String(n).padStart(2, '0');
const T = iso => { const d = new Date(iso); return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()} ${p2(d.getHours())}:${p2(d.getMinutes())}`; };
const chip = s => `<span class="chip ${ST[s][1]}">${ST[s][0]}</span>`;
const byId = id => S.meetings.find(m => m.id === +id) || (S.meeting && S.meeting.id === +id ? S.meeting : null);
let msheet = null;                      // {kind, mid, title, fields, rec, errs, ok}

/* ---------------------------------------------------------------- pieces */
function actions(m, big) {
  const c = big ? ['b-o', 'b-p', 'b-g'] : ['mbtn', 'mbtn ok', 'mbtn off'];
  const my = m.my && m.my.status;
  if (m.status === 'ended') return my ? `<span class="tag ${my === 'present' ? 'c' : 'w'}">${my === 'present' ? 'Đã tham gia' : 'Đã báo vắng'}</span>` : '<span class="tag">Không tham gia</span>';
  const abs = my === 'absent'
    ? `<button class="${c[2]}" data-act="cancelAbsent" data-id="${m.id}">Đã báo vắng</button>`
    : my === 'present' ? '' : `<button class="${c[0]}" data-act="absent" data-id="${m.id}">Báo vắng</button>`;
  const chk = m.status === 'ongoing'
    ? (my === 'present' ? `<button class="${c[2]}" disabled>Đã điểm danh</button>` : `<button class="${c[1]}" data-act="checkin" data-id="${m.id}">Điểm danh</button>`) : '';
  return abs + chk;
}
function card(m, compact) {
  return `<div class="mc${compact ? ' flat' : ''}" data-act="openMeeting" data-id="${m.id}">
    <div class="mc-h"><b>${esc(m.title)}</b>${chip(m.status)}</div>
    <div class="l">Đơn vị tổ chức: ${esc(m.branch || '--')}</div>
    <div class="l">Thời gian bắt đầu: ${T(m.start_at)}</div><div class="l">Thời gian kết thúc: ${T(m.end_at)}</div>
    <div class="l">Tài liệu: ${m.docs.length ? `<button class="lnk" data-act="viewDocs" data-id="${m.id}">Xem tài liệu</button>` : '--'}</div>
    <div class="mact">${actions(m)}</div></div>`;
}
function listHtml() {
  const q = S.mq.trim().toLowerCase();
  const rows = S.meetings.filter(m => m.kind === TABS[S.mtab] && (!q || m.title.toLowerCase().includes(q)));
  return rows.length ? rows.map(m => card(m)).join('')
    : '<div style="text-align:center;padding:50px 20px;color:var(--muted)"><div style="font-size:46px">🗒️</div>Không có cuộc sinh hoạt nào</div>';
}

/* ---------------------------------------------------------------- views */
export function homeMeeting() {
  const next = S.meetings.filter(m => m.status !== 'ended').sort((a, b) => (a.status === 'ongoing' ? -1 : 0) - (b.status === 'ongoing' ? -1 : 0) || a.start_at.localeCompare(b.start_at))[0];
  if (!next) return '';
  return `<div class="news"><h4>Hỗ trợ sinh hoạt chi bộ <button class="lnk" data-act="openMeetings" style="float:right">Xem tất cả</button></h4>${card(next, true)}</div>`;
}
function vMeetings() {
  const tabs = TABS.map((t, i) => `<button class="${S.mtab === i ? 'on' : ''}" data-act="mtab" data-i="${i}">${t}</button>`).join('');
  return hdr('Hỗ trợ sinh hoạt chi bộ', { c: 1 }) + `<div class="tabs">${tabs}</div>
    <div class="msearch"><input id="mq" placeholder="🔍 Tiêu đề sinh hoạt" value="${esc(S.mq)}" autocomplete="off"></div>
    <div class="bwrap"><div class="body" style="padding:0 0 80px" id="mlist">${listHtml()}</div>${isSec() ? '<button class="fab" data-act="mnew" aria-label="Tạo cuộc họp">+</button>' : ''}</div>`;
}
const row = (k, v) => `<div style="display:flex;justify-content:space-between;gap:10px;padding:6px 0;border-bottom:1px dashed var(--line);font-size:13px"><span style="color:var(--muted)">${esc(k)}</span><b style="text-align:right">${esc(v || '--')}</b></div>`;
function vMeeting() {
  const m = S.meeting;
  if (!m) return hdr('Chi tiết sinh hoạt') + '<div class="spin">Đang tải…</div>';
  const c = m.counts, r = m.report;
  const roster = m.roster ? `<div class="sec"><h4>Danh sách đảng viên <small>${c.present} có mặt · ${c.absent} vắng · ${c.total} tổng</small></h4>${m.roster.map(x => {
    const lab = x.status === 'present' ? '<span class="tag c">Có mặt</span>' : x.status === 'absent' ? `<span class="tag w">Vắng: ${esc(x.reason)}</span>` : `<span class="tag">${m.status === 'ended' ? 'Vắng (không báo)' : 'Chưa điểm danh'}</span>`;
    return `<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;padding:6px 0;border-bottom:1px dashed var(--line);font-size:13px"><span>${esc(x.name)}</span><span style="text-align:right">${lab}</span></div>`; }).join('')}</div>`
    : `<div class="sec"><h4>Điểm danh</h4><div style="font-size:13px">${c.present} có mặt · ${c.absent} báo vắng · ${c.total} đảng viên</div>${m.my && m.my.status === 'absent' ? `<div class="note" style="margin:8px 0 0">Đồng chí đã báo vắng: ${esc(m.my.reason)}</div>` : ''}</div>`;
  const rep = r ? `<div class="sec"><h4>Báo cáo kết quả <small>${T(r.sent_at)}</small></h4>${row('Mức độ chuẩn bị', '★'.repeat(+r.prep) + ' (' + r.prep + '/5)')}${row('Tỉ lệ đảng viên tham gia', '★'.repeat(+r.attend) + ' (' + r.attend + '/5)')}${row('Nội dung sinh hoạt', '★'.repeat(+r.content) + ' (' + r.content + '/5)')}${row('Điểm trung bình', r.avg + '/5')}${row('Đảng viên tham gia', r.present + '/' + r.total)}${r.note ? row('Ghi chú', r.note) : ''}</div>` : '';
  const body = `<div class="sec"><h4>${esc(m.title)} ${chip(m.status)}</h4>${row('Loại sinh hoạt', m.kind)}${row('Đơn vị tổ chức', m.branch)}${row('Địa điểm', m.place)}${row('Bắt đầu', T(m.start_at))}${row('Kết thúc', T(m.end_at))}${row('Phân công chuẩn bị', m.preparer)}${m.content ? `<div style="font-size:13px;margin-top:8px"><span style="color:var(--muted)">Nội dung:</span> ${esc(m.content)}</div>` : ''}</div>
    <div class="sec"><h4>Tài liệu <small>${m.docs.length} tài liệu</small></h4>${m.docs.length ? m.docs.map(d => `<div class="doc">📄 ${esc(d)}</div>`).join('') : '<div class="empty">Chưa có tài liệu</div>'}</div>
    ${roster}${m.status === 'ended' ? `<div class="sec"><h4>Kết luận cuộc họp</h4><div style="font-size:13.5px">${esc(m.conclusion || '--')}</div></div>` : ''}${rep}`;
  let foot = '';
  if (isSec()) {
    if (m.status === 'planned') foot += `<div class="row"><button class="b-del" data-act="mdelete" data-id="${m.id}">Xóa cuộc họp</button><button class="b-p" data-act="mstart" data-id="${m.id}">Bắt đầu cuộc họp</button></div>`;
    if (m.status === 'ongoing') foot += `<button class="b-p" data-act="mend" data-id="${m.id}">Kết thúc cuộc họp</button>`;
    if (m.status === 'ended' && !m.report) foot += `<button class="b-p" data-act="mreport" data-id="${m.id}">Gửi báo cáo</button>`;
  }
  const mine = actions(m, true);
  if (mine && m.status !== 'ended') foot += `<div class="row">${mine}</div>`;
  return hdr('Chi tiết sinh hoạt chi bộ', { chip: '' }) + `<div class="bwrap"><div class="body">${body}</div></div>${foot ? `<div class="foot">${foot}</div>` : ''}`;
}

/* ---------------------------------------------------------------- generic form sheet */
function drawMSheet() {
  const s = msheet;
  showSheet(`<div class="sh-bg" data-act="msheetclose"></div><div class="sh"><div class="hd"></div>
    <div class="sh-t">${esc(s.title)}<button class="sh-x" data-act="msheetclose">✕</button></div>
    <div class="sh-b"><div class="fgrid">${s.fields.map(f => fld(f, s.rec[f.key], { attr: 'sf', data: s.rec, err: s.errs[f.key] })).join('')}</div></div>
    <div class="sh-f"><button class="b-g" data-act="msheetclose">Quay lại</button><button class="b-p" data-act="msheetsave">${esc(s.ok)}</button></div></div>`);
}
function readMSheet() {
  const rec = {};
  msheet.fields.forEach(f => {
    if (f.type === 'multi') rec[f.key] = [...document.querySelectorAll(`#shWrap [name="sf_${f.key}"]:checked`)].map(e => e.value);
    else { const el = $('sf_' + f.key); if (el) rec[f.key] = f.type === 'check' ? el.checked : el.value; }
  });
  return rec;
}

/* ---------------------------------------------------------------- setup (called from main.js) */
export function setupMeetings({ render }) {
  const load = async () => { S.meetings = await api.get('/meetings'); };
  const refresh = async () => {
    await load();
    if (S.meeting) { try { S.meeting = await api.get('/meetings/' + S.meeting.id); } catch (e) { S.meeting = null; } }
  };
  const afterChange = async (msg, bad) => { await refresh(); render(); toast(msg, bad); };
  const open = async (kind, mid, title, key, ok) => {
    S.msch = S.msch || await api.get('/meetings/schema');
    msheet = { kind, mid, title, fields: key === 'meeting' ? S.msch.meeting : S.msch[key], rec: {}, errs: {}, ok };
    drawMSheet();
  };

  const acts = {
    async openMeetings() { await load(); S.view = 'meetings'; render(); },
    mtab(el) { S.mtab = +el.dataset.i; render(); },
    async openMeeting(el) { S.meeting = await api.get('/meetings/' + el.dataset.id); S.view = 'meeting'; render(); },
    viewDocs(el) {
      const m = byId(el.dataset.id);
      dlg('Tài liệu liên quan', m.docs.length ? m.docs.map(d => `<div class="doc">📄 ${esc(d)}</div>`).join('') : 'Chưa có tài liệu', '<button class="b-p" data-act="dlgclose">Đóng</button>');
    },
    absent(el) { return open('absent', el.dataset.id, 'Báo vắng', 'absent', 'Xác nhận'); },
    cancelAbsent(el) {
      dlg('Hủy báo vắng', 'Đồng chí muốn hủy báo vắng cuộc họp này?', `<button class="b-g" data-act="dlgclose">Đóng</button><button class="b-p" data-act="doCancelAbsent" data-id="${el.dataset.id}">Hủy báo vắng</button>`);
    },
    async doCancelAbsent(el) { closeDlg(); await api.del(`/meetings/${el.dataset.id}/attendance`); await afterChange('Đã hủy báo vắng'); },
    async checkin(el) { await api.post(`/meetings/${el.dataset.id}/checkin`); await afterChange('Điểm danh thành công'); },
    mnew() { return open('create', null, 'Đăng ký sinh hoạt chi bộ', 'meeting', 'Xác nhận'); },
    mend(el) { return open('end', el.dataset.id, 'Kết luận cuộc họp', 'end', 'Kết thúc'); },
    mreport(el) { return open('report', el.dataset.id, 'Chấm điểm chất lượng & gửi báo cáo', 'report', 'Gửi báo cáo'); },
    async mstart(el) { await api.post(`/meetings/${el.dataset.id}/start`); await afterChange('Cuộc họp đã bắt đầu — đảng viên có thể điểm danh'); },
    mdelete(el) {
      dlg('Xóa cuộc họp', 'Bạn có chắc chắn muốn xóa cuộc họp này không?', `<button class="b-g" data-act="dlgclose">Đóng</button><button class="b-p" data-act="doDelete" data-id="${el.dataset.id}">Xóa</button>`);
    },
    async doDelete(el) { closeDlg(); await api.del('/meetings/' + el.dataset.id); S.meeting = null; S.view = 'meetings'; await afterChange('Xóa cuộc họp thành công'); },
    msheetclose() { msheet = null; closeSheet(); },
    async msheetsave() {
      const s = msheet, rec = readMSheet();
      const url = { create: '/meetings', absent: `/meetings/${s.mid}/absent`, end: `/meetings/${s.mid}/end`, report: `/meetings/${s.mid}/report` }[s.kind];
      let created;
      try { created = await api.post(url, rec); }
      catch (e) {
        if (e.status === 422 && e.detail.errors) { s.rec = rec; s.errs = e.detail.errors; drawMSheet(); toast('Vui lòng kiểm tra lại các trường báo lỗi', 1); return; }
        throw e;
      }
      msheet = null; closeSheet();
      const msg = { create: 'Đăng ký thành công', absent: 'Báo vắng thành công', end: 'Kết thúc cuộc họp thành công', report: 'Gửi báo cáo thành công' }[s.kind];
      if (s.kind === 'create') { S.mtab = Math.max(0, TABS.indexOf(created.kind)); S.mq = ''; }
      await afterChange(msg);
    },
  };
  // live search without re-rendering the input
  document.addEventListener('input', e => { if (e.target.id === 'mq') { S.mq = e.target.value; $('mlist').innerHTML = listHtml(); } });
  return { views: { meetings: vMeetings, meeting: vMeeting }, acts, load, refresh };
}
