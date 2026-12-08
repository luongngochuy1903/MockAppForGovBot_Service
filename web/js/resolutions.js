/* Học tập nghị quyết — list + search + filter sheet, detail (read aloud, files, video), complete. */
import { S } from './state.js';
import { api } from './api.js';
import { $, esc, dlg, toast, showSheet, closeSheet } from './ui.js';
import { hdr } from './shared.js';

const ST = { planned: ['Chưa diễn ra', 'wait'], ongoing: ['Đang diễn ra', 'go'], ended: ['Đã kết thúc', 'draft'] };
const p2 = n => String(n).padStart(2, '0');
const T = iso => { const d = new Date(iso); return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()} ${p2(d.getHours())}:${p2(d.getMinutes())}`; };
const chip = r => r.done ? '<span class="chip go">Hoàn thành</span>' : `<span class="chip ${ST[r.status][1]}">${ST[r.status][0]}</span>`;
const kv = (k, v) => `<div class="kv"><span>${esc(k)}</span><b>${esc(v || '--')}</b></div>`;
const FILE_COLOR = { pdf: '#ef4444', doc: '#3b82f6', xlsx: '#16a34a' };
const fileRow = f => `<div class="file"><i style="background:${FILE_COLOR[f.kind] || '#6b7280'}">${esc((f.kind || 'file').toUpperCase().slice(0, 4))}</i><span>${esc(f.name)} <small>(${esc(f.size)})</small></span></div>`;
const filtered = () => Object.values(S.rf).some((v, i) => i > 0 && v);          // q is not a "filter"
let tts = { on: false, timer: null, t0: 0 };

/* ---------------------------------------------------------------- list */
function card(r) {
  return `<div class="mc" data-act="openRes" data-id="${r.id}"><div class="mc-h"><b>${esc(r.title)}</b></div>${chip(r)}
    <div style="height:6px"></div>${kv('Địa điểm tổ chức', r.place)}${kv('Loại hình', r.kind)}${kv('Thời gian bắt đầu', T(r.start_at))}${kv('Thời gian kết thúc', T(r.end_at))}
    <button class="lnk" data-act="resDocs" data-id="${r.id}" style="margin-top:4px">Xem tài liệu</button></div>`;
}
const listHtml = () => S.resolutions.length ? S.resolutions.map(card).join('')
  : '<div style="text-align:center;padding:50px 20px;color:var(--muted)"><div style="font-size:46px">🗒️</div>Không có dữ liệu phù hợp</div>';
function vResolutions() {
  return hdr('Học tập nghị quyết', { c: 1 }) + `<div class="msearch" style="display:flex;gap:8px;align-items:center">
    <input id="rq" placeholder="🔍 Tiêu đề" value="${esc(S.rf.q)}" autocomplete="off">
    <button class="filt${filtered() ? ' on' : ''}" data-act="resFilter" aria-label="Bộ lọc"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 8h9M17 8h3M4 16h3M11 16h9"/><circle cx="15" cy="8" r="2"/><circle cx="9" cy="16" r="2"/></svg></button></div>
    <div class="bwrap"><div class="body" style="padding:0 0 30px" id="rlist">${listHtml()}</div></div>`;
}

/* ---------------------------------------------------------------- detail */
function vResolution() {
  const r = S.res;
  if (!r) return hdr('Xem chi tiết', { c: 1 }) + '<div class="spin">Đang tải…</div>';
  const content = esc(r.content).split('\n').map(l => /^\s*-/.test(l) ? `<div class="bl">${l.replace(/^\s*-\s*/, '')}</div>` : `<div>${l}</div>`).join('');
  const body = `<div class="sec"><h3 style="font-size:16px;margin-bottom:8px">${esc(r.title)}</h3>${chip(r)}
    <div class="player"><button class="play" id="playBtn" data-act="resPlay" aria-label="Nghe">▶</button><span id="ptime">00:00</span><div class="bar"><i id="pbar"></i></div><span>🔊</span>
      <select id="voice"><option>Giọng nữ miền Bắc</option><option>Giọng nam miền Bắc</option><option>Giọng nữ miền Nam</option></select></div>
    <div class="info">📍 ${esc(r.place)}</div><div class="info">🌐 ${esc(r.kind)}</div><div class="info">🕒 ${T(r.start_at)} - ${T(r.end_at)}</div></div>
    <div class="sec"><h4>Nội dung nghị quyết</h4><div style="font-size:13.5px;line-height:1.6">${content}</div></div>
    <div class="sec"><h4>Tài liệu đính kèm</h4>${r.docs.length ? r.docs.map(fileRow).join('') : '<div class="empty">Chưa có tài liệu</div>'}</div>
    <div class="sec"><h4>Video</h4><div style="font-size:12.5px;color:var(--muted)">Đường dẫn video</div>
      ${r.video_url ? `<a class="lnk" href="${esc(r.video_url)}" target="_blank" rel="noopener noreferrer">🔗 ${esc(r.video_url)}</a>
      <a class="thumb" href="${esc(r.video_url)}" target="_blank" rel="noopener noreferrer"><span>▶</span></a>` : '<div class="empty">Chưa có video</div>'}</div>`;
  const canDone = r.status === 'ongoing' && !r.done;
  const foot = `<div class="row"><button class="b-o" data-act="back">Đóng</button>${canDone ? '<button class="b-p" data-act="resDone">Hoàn thành</button>' : ''}</div>`;
  return hdr('Xem chi tiết', { c: 1 }) + `<div class="bwrap"><div class="body">${body}</div></div><div class="foot">${foot}</div>`;
}

/* ---------------------------------------------------------------- read aloud (browser speech synthesis) */
function ttsStop() {
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  clearInterval(tts.timer); tts.on = false;
  const b = $('playBtn'); if (b) b.textContent = '▶';
}
function ttsToggle() {
  if (!('speechSynthesis' in window)) { toast('Trình duyệt này không hỗ trợ đọc văn bản', 1); return; }
  if (tts.on) { ttsStop(); return; }
  const text = S.res.title + '. ' + S.res.content.replace(/\n/g, ' ');
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'vi-VN'; u.pitch = $('voice').value.includes('nam') ? 0.6 : 1.1;
  const v = speechSynthesis.getVoices().find(x => x.lang.toLowerCase().startsWith('vi')); if (v) u.voice = v;
  u.onboundary = e => { const bar = $('pbar'); if (bar) bar.style.width = Math.min(100, e.charIndex / text.length * 100) + '%'; };
  u.onend = u.onerror = () => { ttsStop(); const bar = $('pbar'); if (bar) bar.style.width = '0'; };
  speechSynthesis.cancel(); speechSynthesis.speak(u);
  tts = { on: true, t0: Date.now(), timer: setInterval(() => { const s = Math.floor((Date.now() - tts.t0) / 1000), t = $('ptime'); if (t) t.textContent = p2(Math.floor(s / 60)) + ':' + p2(s % 60); }, 500) };
  $('playBtn').textContent = '⏸';
}

/* ---------------------------------------------------------------- setup */
export function setupResolutions({ render }) {
  const query = () => {
    const p = new URLSearchParams();
    [['q', S.rf.q], ['status', S.rf.status], ['done', S.rf.done], ['day', S.rf.day]].forEach(([k, v]) => v && p.set(k, v));
    return '/resolutions' + (p.toString() ? '?' + p : '');
  };
  const load = async () => { S.resolutions = await api.get(query()); };
  let t;
  document.addEventListener('input', e => {
    if (e.target.id !== 'rq') return;
    S.rf.q = e.target.value; clearTimeout(t);
    t = setTimeout(async () => { try { await load(); const l = $('rlist'); if (l) l.innerHTML = listHtml(); } catch (err) { toast(err.message, 1); } }, 250);
  });
  const filterSheet = () => showSheet(`<div class="sh-bg" data-act="resFilterClose"></div><div class="sh"><div class="hd"></div>
    <div class="sh-t">Bộ lọc<button class="sh-x" data-act="resFilterClose">✕</button></div>
    <div class="sh-b"><div class="fgrid">
      <div class="f"><label>Trạng thái</label><select id="rf_status"><option value="">-- Chọn --</option>${Object.entries(ST).map(([k, v]) => `<option value="${k}"${S.rf.status === k ? ' selected' : ''}>${v[0]}</option>`).join('')}</select></div>
      <div class="f"><label>Trạng thái hoàn thành</label><select id="rf_done"><option value="">-- Chọn --</option><option value="done"${S.rf.done === 'done' ? ' selected' : ''}>Hoàn thành</option><option value="todo"${S.rf.done === 'todo' ? ' selected' : ''}>Chưa hoàn thành</option></select></div>
      <div class="f"><label>Thời gian</label><input id="rf_day" type="date" value="${esc(S.rf.day)}"></div></div></div>
    <div class="sh-f"><button class="b-o" data-act="resFilterReset">Đặt lại</button><button class="b-p" data-act="resFilterApply">Áp dụng</button></div></div>`);
  const apply = async () => { closeSheet(); await load(); render(); };

  const acts = {
    async openResolutions() { S.rf = { q: '', status: '', done: '', day: '' }; await load(); S.view = 'resolutions'; render(); },
    async openRes(el) { S.res = await api.get('/resolutions/' + el.dataset.id); S.view = 'resolution'; render(); },
    async resDocs(el) {
      const r = S.resolutions.find(x => x.id === +el.dataset.id);
      dlg('Danh sách tài liệu', r.docs.length ? r.docs.map(fileRow).join('') : 'Chưa có tài liệu', '<button class="b-o" data-act="dlgclose" style="width:100%">Đóng</button>');
    },
    resFilter: filterSheet,
    resFilterClose() { closeSheet(); },
    async resFilterApply() { S.rf.status = $('rf_status').value; S.rf.done = $('rf_done').value; S.rf.day = $('rf_day').value; await apply(); },
    async resFilterReset() { S.rf.status = S.rf.done = S.rf.day = ''; await apply(); },
    resPlay: ttsToggle,
    async resDone() {
      S.res = await api.post(`/resolutions/${S.res.id}/complete`); await load(); render();
      toast('Hoàn thành học tập nghị quyết thành công');
    },
  };
  return { views: { resolutions: vResolutions, resolution: vResolution }, acts, load, stopAudio: ttsStop };
}
