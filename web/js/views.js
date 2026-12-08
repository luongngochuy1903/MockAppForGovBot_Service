import { S, steps, editable, STATUS, fieldsOf } from './state.js';
import { esc, fld, tpl, DT } from './ui.js';

import { hdr } from './shared.js';
import { homeMeeting } from './meetings.js';
const recName = () => ((S.cur && S.cur.data.full_name) || (S.me && S.me.full_name) || 'ĐẢNG VIÊN').toUpperCase();
const chip = st => { const [t, c] = STATUS[st] || [st, 'draft']; return `<span class="chip ${c}">${t}</span>`; };
const spin = '<div class="spin">Đang tải…</div>';

export function vLogin() {
  return `<div class="login">
    <div class="star" style="background:#fde047;color:var(--pri);width:56px;height:56px;border-radius:50%;display:grid;place-items:center;font-size:30px">★</div>
    <h1>SỔ TAY ĐẢNG VIÊN ĐIỆN TỬ</h1><p>Đăng nhập để cập nhật thông tin đảng viên</p>
    <div class="lerr" id="lerr"></div>
    <div class="f"><label for="lg_u">Tên đăng nhập</label><input id="lg_u" autocomplete="username" value="dangvien"></div>
    <div class="f"><label for="lg_p">Mật khẩu</label><input id="lg_p" type="password" autocomplete="current-password" value="123456"></div>
    <button class="b-p" data-act="login">Đăng nhập</button>
    <div class="hint">Tài khoản demo: dangvien · moi · bithu (mật khẩu 123456)</div></div>`;
}

export function vHome() {
  return `<div class="home-h"><div class="star">★</div><div><small>SỔ TAY</small><b>ĐẢNG VIÊN ĐIỆN TỬ</b></div></div>
  <div class="home-b">
   <div class="hello">Xin chào, <b>${esc(S.me.full_name)}</b> 👋<br><span style="color:var(--muted);font-size:12.5px">Cập nhật hồ sơ đảng viên ngay trên ứng dụng.</span></div>
   <button class="cta" data-act="openUpdate">📝 Cập nhật thông tin Đảng viên <span>→</span></button>
   <div class="tiles">
    <button class="tile" data-act="tile" data-t="info"><i>👤</i>Thông tin đảng viên</button>
    <button class="tile" data-act="openMeetings"><i>👥</i>Sinh hoạt chi bộ</button>
    <button class="tile" data-act="openResolutions"><i>📖</i>Học tập nghị quyết</button>
    <button class="tile" data-act="openDues"><i>💰</i>Đảng phí</button>
    <button class="tile" data-act="openMembers"><i>🧑‍🤝‍🧑</i>Đảng viên chi bộ</button>
    <button class="tile" data-act="openAgenda"><i>🗓️</i>Lịch công tác</button>
   </div>
   ${homeMeeting()}
   <div class="news"><h4>Thông báo mới</h4>
    <div class="nitem">Hướng dẫn cập nhật thông tin hồ sơ Đảng viên<small>05/12/2026</small></div>
    <div class="nitem">Kế hoạch sinh hoạt chi bộ tháng 12<small>01/12/2026</small></div></div>
  </div>
  <div class="tabbar"><button class="on"><i>🏠</i>Trang chủ</button><button data-act="tile"><i>🔔</i>Thông báo</button><button data-act="profile"><i>🙍</i>Cá nhân</button></div>`;
}

export function vMenu() {
  return hdr('Thông tin đảng viên', { c: 1 }) + `<div style="flex:1;background:var(--bg)">
   <button class="mi" data-act="official"><span class="ic">📂</span><span><b>Xem thông tin chính thức</b><small>Xem thông tin đảng viên</small></span><span class="ar">›</span></button>
   <button class="mi" data-act="openUpdate"><span class="ic">📂</span><span><b>Cập nhật thông tin</b><small>Thực hiện cập nhật thông tin đảng viên</small></span><span class="ar">›</span></button></div>`;
}

const row = (k, v) => `<div style="display:flex;justify-content:space-between;gap:10px;padding:6px 0;border-bottom:1px dashed var(--line);font-size:13px"><span style="color:var(--muted)">${esc(k)}</span><b style="text-align:right">${esc(v || '--')}</b></div>`;

function cards(st, recs, attrs = () => '') {
  return recs.length ? recs.map((r, i) => {
    const t = st.card;
    return `<button class="rc" ${attrs(r, i)}><span><div class="t">${esc(tpl(t.title, r))}</div>${t.lines.map(l => tpl(l, r)).filter(x => !/^[^:]*:\s*--$/.test(x) && x !== '--').map(x => `<div class="l">${esc(x)}</div>`).join('')}</span></button>`;
  }).join('') : '<div class="empty">Chưa có bản ghi nào</div>';
}

export function vOfficial() {
  const o = S.official;
  if (!o) return hdr('Thông tin đảng viên') + spin;
  const body = steps().map(st => st.kind === 'form'
    ? `<div class="sec"><h4>${esc(st.title)}</h4>${fieldsOf(st).filter(f => o.data[f.key]).map(f => row(f.label.replace(/^\d+\)\s*/, ''), o.data[f.key])).join('') || '<div class="empty">Chưa có thông tin</div>'}</div>`
    : `<div class="sec"><h4>${esc(st.heading)}</h4>${cards(st, o.records[st.id] || [], () => 'disabled')}</div>`).join('');
  return hdr('Thông tin đảng viên', { chip: '<span class="chip ok">Chính thức</span>' }) + `<div class="bwrap"><div class="body">${body}</div></div><div class="foot"><button class="b-p" data-act="openUpdate">Cập nhật thông tin</button></div>`;
}

export function vList() {
  const list = S.updates;
  const rows = list.length ? list.map(u => `<button class="lrow" data-act="openDoc" data-id="${u.id}"><b>${esc((u.data.full_name || S.me.full_name).toUpperCase())}</b>
    <small>Thời gian cập nhật: ${esc(DT(u.updated_at))}</small><small>Đơn vị xử lý: ${esc(u.data.branch || '--')}</small>
    <small>Nhóm thông tin thay đổi: ${u.changed.length ? u.changed.map(c => `<span class="tag c">${esc(c)}</span>`).join('') : '<span class="tag">Chưa thay đổi</span>'}</small>${chip(u.status)}</button>`).join('')
    : `<div style="text-align:center;padding:60px 20px;color:var(--muted)"><div style="font-size:54px">🗒️</div><b style="color:var(--ink);font-size:14px">Không có dữ liệu phù hợp!</b><br><span style="font-size:13px">Bấm “+” để tạo phiếu cập nhật thông tin.</span></div>`;
  return hdr('Danh sách cập nhật thông tin', { c: 1, right: '<span class="ico">⏷</span>' }) + `<div class="bwrap"><div class="body" style="padding:0 0 80px"><div style="padding:10px 14px 0;font-size:12.5px;color:var(--muted)">🟢 Tổng: ${list.length} bản ghi</div>${rows}</div><button class="fab" data-act="fab" aria-label="Thêm mới">+</button></div>`;
}

function stepBody(pend) {
  const st = steps()[S.step], d = S.cur.data;
  if (st.kind === 'form')
    return st.groups.map(g => {
      const inner = g.f.map(f => fld(f, d[f.key], { attr: 'df', data: d, disabled: pend, err: S.errs[f.key] })).join('');
      return g.f[0].type === 'radio' && !g.h ? `<div class="sec">${inner}</div>` : `<div class="sec"><h4>${esc(g.h)}</h4><div class="fgrid">${inner}</div></div>`;
    }).join('');
  const list = S.cur.records[st.id] || [];
  const errOf = i => S.recErrs.filter(e => e.step === S.step && e.index === i);
  const html = list.length ? list.map((r, i) => {
    const errs = errOf(i), c = st.card;
    return `<button class="rc${errs.length ? ' bad' : ''}" data-act="edit" data-id="${r._id}"${pend ? ' disabled' : ''}><span><div class="t">${esc(tpl(c.title, r))}</div>${c.lines.map(l => tpl(l, r)).filter(x => !/^[^:]*:\s*--$/.test(x) && x !== '--').map(x => `<div class="l">${esc(x)}</div>`).join('')}${errs.map(e => `<div class="l e">⚠ ${esc(e.message)}</div>`).join('')}</span><span class="dots">⋮</span></button>`;
  }).join('') : '<div class="empty">Chưa có bản ghi nào</div>';
  return `<div class="sec"><h4>${esc(st.heading)}</h4><div class="tot">Tổng: ${list.length} bản ghi</div>${html}</div>`;
}

const timeline = (ev, pending) => `<div class="tl">${ev.map(e => `<div>${esc(e.label)}<small>${esc(DT(e.at))}${e.note ? ' · ' + esc(e.note) : ''}</small></div>`).join('')}${pending ? '<div class="w">Chi bộ xem xét và phê duyệt<small>Đang chờ</small></div>' : ''}</div>`;

export function vForm() {
  if (!S.cur) return hdr('Thông tin đảng viên') + spin;
  const pend = !editable(), st = steps()[S.step], last = S.step === steps().length - 1, c = S.cur;
  const right = (pend ? '<span class="ico">🖨</span>' : '') + '<span class="ico">☰</span>';
  const tabs = ['Thông tin đảng viên', 'Quy trình xử lý', 'Lịch sử'].map((t, i) => `<button class="${S.tab === i ? 'on' : ''}" data-act="tab" data-i="${i}">${t}</button>`).join('');
  const stepper = S.tab === 0 ? `<div class="stepper" id="stepper">${steps().map((s, i) => `<button class="stp${S.visited.has(i) ? ' vis' : ''}${i === S.step ? ' on' : ''}" data-act="step" data-i="${i}"><b>${i + 1}</b>${esc(s.title)}</button>`).join('')}</div>` : '';
  const rej = c.status === 'rejected' ? c.events.filter(e => e.action === 'rejected').pop() : null;
  let body;
  if (S.tab === 0) body = (rej ? `<div class="note" style="margin:0 0 12px">Phiếu bị từ chối: ${esc(rej.note)}</div>` : '') + stepBody(pend);
  else if (S.tab === 1) body = `<div class="sec"><h4>Quy trình xử lý</h4>${timeline(c.events, c.status === 'pending')}</div>` + (c.status === 'pending' ? `<div class="demo"><b>Mô phỏng (demo)</b> — đóng vai Bí thư chi bộ xử lý phiếu này:<div class="row"><button class="b-o" data-act="reject">Từ chối</button><button class="b-p" data-act="approve">Phê duyệt</button></div></div>` : '');
  else body = `<div class="sec"><h4>Lịch sử cập nhật</h4>${timeline([...c.events].reverse(), false)}</div>`;
  let foot;
  if (c.status === 'pending') foot = `<div class="row"><button class="b-o" data-act="${last ? 'back' : 'next'}">${last ? 'Quay lại danh sách' : 'Tiếp tục xem'}</button></div><button class="b-p" data-act="recall">Thu hồi</button>`;
  else if (c.status === 'approved') foot = `<div class="row"><button class="b-o" data-act="${last ? 'back' : 'next'}">${last ? 'Quay lại danh sách' : 'Tiếp tục xem'}</button></div>`;
  else if (last) foot = `<div class="row"><button class="b-g" data-act="prev">Quay lại</button><button class="b-o" data-act="savedraft">Lưu nháp</button></div><button class="b-p" data-act="send">Gửi phê duyệt</button>`;
  else foot = `<div class="row"><button class="b-g" data-act="prev">Quay lại</button><button class="b-p" data-act="next">Tiếp tục sửa</button></div>`;
  const fab = (!pend && S.tab === 0 && st.kind === 'list') ? `<button class="fab" data-act="add" aria-label="Thêm mới">+</button>` : '';
  return hdr('Thông tin đảng viên', { chip: chip(c.status), right }) + `<div class="tabs">${tabs}</div>${stepper}<div class="bwrap"><div class="body" id="fbody">${body}</div>${fab}</div><div class="foot">${foot}</div>`;
}

export function sheetHtml(sheet) {
  const st = steps()[sheet.si];
  const fields = st.fields.map(f => fld(f, sheet.rec[f.key], { attr: 'sf', data: sheet.rec, err: sheet.errs[f.key] })).join('');
  return `<div class="sh-bg" data-act="sheetclose"></div><div class="sh"><div class="hd"></div>
   <div class="sh-t">${esc(sheet.rid == null ? st.add : st.edit)}<button class="sh-x" data-act="sheetclose">✕</button></div>
   <div class="sh-b"><div class="fgrid">${fields}</div></div>
   <div class="sh-f">${sheet.rid == null ? '<button class="b-g" data-act="sheetclose">Quay lại</button>' : '<button class="b-del" data-act="sheetdel">Xóa</button>'}<button class="b-p" data-act="sheetsave">Lưu</button></div></div>`;
}

export const cardTitle = (st, r) => tpl(st.card.title, r);
export { recName };
