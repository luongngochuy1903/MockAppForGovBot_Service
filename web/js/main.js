import { S, steps, editable, fieldsOf } from './state.js';
import { api, ApiError } from './api.js';
import { $, esc, dlg, closeDlg, toast, showSheet, closeSheet, fit, optsFor } from './ui.js';
import * as V from './views.js';
import { setupMeetings } from './meetings.js';
import { setupResolutions } from './resolutions.js';
import { setupExtras } from './extras.js';
import { setupDues } from './dues.js';
import './govbot.js';                               // GovBot assistant (loads only if the server has dropin-govbot)

const VIEWS = { login: V.vLogin, home: V.vHome, menu: V.vMenu, official: V.vOfficial, list: V.vList, form: V.vForm };
const M = setupMeetings({ render: () => render() });
const R = setupResolutions({ render: () => render() });
const X = setupExtras({ render: () => render() });
const D = setupDues({ render: () => render() });
let sheet = null;                       // {si, rid, rec, errs}
let saving = Promise.resolve();         // serialises draft saves
let busy = false;
Object.assign(VIEWS, M.views, R.views, X.views, D.views);

/* ============================== rendering ============================== */
function render() {
  $('screen').innerHTML = VIEWS[S.view]();
  const st = $('stepper'), a = st && st.querySelector('.stp.on');
  if (a) st.scrollLeft = a.offsetLeft - st.clientWidth / 2 + a.clientWidth / 2;
  dispatchEvent(new Event('app:render'));          // lets the GovBot widget show/hide itself
}
function paintErrors() {
  document.querySelectorAll('#fbody [data-wrap]').forEach(w => {
    const m = S.errs[w.dataset.wrap];
    w.classList.toggle('has-err', !!m);
    const em = w.querySelector('.emsg'); if (em) em.textContent = m || '';
  });
}
const clock = () => { const d = new Date(); $('clock').textContent = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };

/* ============================== data helpers ============================== */
async function loadAll() {
  [S.schema, S.official] = await Promise.all([api.get('/form-schema'), api.get('/official')]);
}
const setCur = u => { S.cur = u; };
function openCur(u) {
  setCur(u); S.view = 'form'; S.tab = 0; S.step = 0; S.visited = new Set([0]); S.errs = {}; S.recErrs = []; S.filled = new Set();
}
async function refreshList() { S.updates = await api.get('/updates'); }

/* read the visible step-1 style inputs into S.cur.data */
function readStep() {
  if (S.view !== 'form' || S.tab !== 0 || !editable() || steps()[S.step].kind !== 'form') return false;
  document.querySelectorAll('#fbody [data-field]').forEach(e => {
    const k = e.dataset.field;
    if (e.type === 'radio') { if (e.checked) S.cur.data[k] = e.value; return; }
    S.cur.data[k] = e.type === 'checkbox' ? e.checked : e.value;
  });
  return true;
}
/* save the visible step to the server (never blocks on format errors; they are shown inline) */
function persist() {
  if (!readStep()) return saving;
  const st = steps()[S.step], patch = {}, id = S.cur.id;
  fieldsOf(st).forEach(f => { patch[f.key] = S.cur.data[f.key] ?? (f.type === 'check' ? false : ''); });
  saving = saving
    .then(() => api.patch(`/updates/${id}`, { data: patch }))
    .then(r => {
      if (!S.cur || S.cur.id !== id) return;
      S.cur.updated_at = r.updated_at; S.cur.changed = r.changed;
      fieldsOf(st).forEach(f => delete S.errs[f.key]);
      Object.assign(S.errs, r.errors);
      if (S.view === 'form') paintErrors();
    })
    .catch(handleErr);
  return saving;
}
function handleErr(e) {
  if (e instanceof ApiError && e.status === 401) { S.view = 'login'; S.me = null; render(); toast('Phiên đăng nhập đã hết hạn', 1); return; }
  toast(e.message || 'Có lỗi xảy ra', 1);
}
/* distribute a server error list ([{step,index,key,message}]) onto the UI and jump to the first one */
function showErrors(list) {
  S.errs = {}; S.recErrs = [];
  list.forEach(e => { if (e.index === null) S.errs[e.key] = e.message; else S.recErrs.push(e); });
  const first = list[0];
  S.step = first.step; S.tab = 0; S.visited.add(first.step); render();
  toast(`Còn ${list.length} lỗi cần chỉnh sửa (bước ${first.step + 1})`, 1);
}
const gotoStep = async i => { await persist(); S.step = Math.max(0, Math.min(steps().length - 1, i)); S.visited.add(S.step); render(); };

/* ============================== bottom sheet (list records) ============================== */
const drawSheet = () => showSheet(V.sheetHtml(sheet));
function readSheet() {
  const rec = {};
  steps()[sheet.si].fields.forEach(f => { const el = $('sf_' + f.key); if (el) rec[f.key] = f.type === 'check' ? el.checked : el.value; });
  return rec;
}
const recById = (st, id) => (S.cur.records[st.id] || []).find(r => r._id === +id);

/* ============================== actions ============================== */
const ACT = {
  async login() {
    const r = await api.post('/auth/login', { username: $('lg_u').value, password: $('lg_p').value }).catch(e => {
      const b = $('lerr'); b.textContent = e.message; b.style.display = 'block'; throw Object.assign(e, { handled: true });
    });
    S.me = r; await loadAll(); await M.load(); S.view = 'home'; render();
  },
  async logout() { closeDlg(); await api.post('/auth/logout'); S.me = null; S.cur = null; S.view = 'login'; render(); },
  profile() {
    dlg('Tài khoản', `<b>${esc(S.me.full_name)}</b><br>Tên đăng nhập: ${esc(S.me.username)}`, '<button class="b-g" data-act="dlgclose">Đóng</button><button class="b-p" data-act="logout">Đăng xuất</button>');
  },
  async openUpdate() { await refreshList(); S.view = 'list'; render(); },
  tile(el) { if (el.dataset.t === 'info') { S.view = 'menu'; render(); } else toast('Chức năng này chưa có trong bản hiện tại', 1); },
  async official() { S.official = await api.get('/official'); S.view = 'official'; render(); },
  async back() {
    await persist();
    if (S.view === 'form') await refreshList();
    if (S.view === 'meetings' || S.view === 'meeting') { S.meeting = null; await M.load(); }
    if (S.view === 'resolution') { R.stopAudio(); S.res = null; await R.load(); }
    if (S.view === 'resolutions') R.stopAudio();
    S.view = D.backTo(S.view) || ({ form: 'list', list: 'home', official: 'menu', menu: 'home', meetings: 'home', meeting: 'meetings', resolutions: 'home', resolution: 'resolutions', members: 'home', member: 'members', agenda: 'home' })[S.view] || 'home'; render();
  },
  async fab() {
    try { openCur(await api.post('/updates')); }
    catch (e) {
      if (e.status === 409 && e.detail && e.detail.id) { openCur(await api.get('/updates/' + e.detail.id)); toast('Đang mở phiếu chưa hoàn tất của đồng chí'); }
      else throw e;
    }
    render();
  },
  async openDoc(el) { openCur(await api.get('/updates/' + el.dataset.id)); render(); },
  async tab(el) { await persist(); S.tab = +el.dataset.i; render(); },
  step(el) { return gotoStep(+el.dataset.i); },
  prev() { return S.step === 0 ? ACT.back() : gotoStep(S.step - 1); },
  next() { return gotoStep(S.step + 1); },
  async savedraft() { await persist(); await refreshList(); S.view = 'list'; render(); toast('Lưu nháp thành công'); },
  async send() {
    await persist();
    const v = await api.get(`/updates/${S.cur.id}/validate`);
    if (!v.valid) return showErrors(v.errors);
    S.errs = {}; S.recErrs = [];
    dlg('Xác nhận và gửi phê duyệt', `Đồng chí chắc chắn xác nhận <b>toàn bộ thông tin</b> đã chính xác. Thông tin sẽ được gửi đến <b>${esc(S.cur.data.branch || '')}</b> để xem xét và phê duyệt.`,
      '<button class="b-g" data-act="dlgclose">Đóng</button><button class="b-p" data-act="dlgsend">Gửi</button>');
  },
  async dlgsend() {
    closeDlg();
    try { setCur(await api.post(`/updates/${S.cur.id}/submit`)); }
    catch (e) { if (e.status === 422) return showErrors(e.detail.errors); throw e; }
    S.step = steps().length - 1; S.errs = {}; S.recErrs = []; render(); toast('Gửi phê duyệt thành công');
  },
  dlgclose() { closeDlg(); },
  async recall() { setCur(await api.post(`/updates/${S.cur.id}/recall`)); render(); toast('Phiếu thu hồi thành công, trở về trạng thái lưu nháp'); },
  async approve() { setCur(await api.post(`/updates/${S.cur.id}/approve`)); S.official = await api.get('/official'); render(); toast('Chi bộ đã phê duyệt — thông tin chính thức được cập nhật'); },
  async reject() { setCur(await api.post(`/updates/${S.cur.id}/reject`)); S.tab = 0; render(); toast('Chi bộ đã từ chối phiếu — đồng chí chỉnh sửa và gửi lại', 1); },

  add() { sheet = { si: S.step, rid: null, rec: {}, errs: {} }; drawSheet(); },
  edit(el) {
    const st = steps()[S.step], r = recById(st, el.dataset.id); if (!r) return;
    const { _id, ...rec } = r; sheet = { si: S.step, rid: _id, rec, errs: {} }; drawSheet();
  },
  sheetclose() { sheet = null; closeSheet(); },
  async sheetsave() {
    const st = steps()[sheet.si], rec = readSheet(), adding = sheet.rid == null;
    try {
      setCur(adding ? await api.post(`/updates/${S.cur.id}/records/${st.id}`, rec) : await api.put(`/updates/${S.cur.id}/records/${st.id}/${sheet.rid}`, rec));
    } catch (e) {
      if (e.status === 422 && e.detail.errors) { sheet.rec = rec; sheet.errs = e.detail.errors; drawSheet(); toast('Vui lòng kiểm tra lại các trường báo lỗi', 1); return; }
      throw e;
    }
    S.recErrs = S.recErrs.filter(x => x.step !== sheet.si); sheet = null; closeSheet(); render();
    toast((adding ? 'Thêm mới ' : 'Cập nhật ') + st.noun + ' thành công');
  },
  sheetdel() {
    const st = steps()[sheet.si];
    dlg('Xóa ' + st.noun, `Bạn có chắc chắn muốn xóa ${st.noun} "<b>${esc(V.cardTitle(st, sheet.rec))}</b>" không?<br><br>Lưu ý: Hành động này không thể hoàn tác.`,
      '<button class="b-g" data-act="dlgclose">Đóng</button><button class="b-p" data-act="sheetdelok">Xóa</button>');
  },
  async sheetdelok() {
    const st = steps()[sheet.si]; closeDlg();
    setCur(await api.del(`/updates/${S.cur.id}/records/${st.id}/${sheet.rid}`));
    S.recErrs = []; sheet = null; closeSheet(); render(); toast('Xóa ' + st.noun + ' thành công');
  },
};

Object.assign(ACT, M.acts, R.acts, X.acts, D.acts);
document.addEventListener('click', async e => {
  const el = e.target.closest('[data-act]');
  if (!el || el.disabled || !ACT[el.dataset.act] || busy) return;
  busy = true;
  try { await ACT[el.dataset.act](el); } catch (err) { if (!err.handled) handleErr(err); } finally { busy = false; }
});
document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.id === 'lg_p') document.querySelector('[data-act="login"]').click(); });

/* a manual edit takes the field back from an assistant; clears its inline error */
document.addEventListener('input', e => {
  const t = e.target, k = t.dataset && t.dataset.field; if (!k) return;
  if (S.filled.delete(k)) { t.classList.remove('ai'); const b = t.closest('[data-wrap]')?.querySelector('.bdg'); if (b) b.remove(); }
  delete S.errs[k]; const w = t.closest('[data-wrap]'); if (w) { w.classList.remove('has-err'); const m = w.querySelector('.emsg'); if (m) m.textContent = ''; }
});
document.addEventListener('change', e => {
  const t = e.target;
  if (t.dataset && t.dataset.field) {
    if (!readStep()) return;
    const k = t.dataset.field; let again = false;
    fieldsOf(steps()[S.step]).forEach(f => {
      if (f.optionsBy && f.optionsBy.field === k) { S.cur.data[f.key] = ''; again = true; }   // dependent select resets
      if (f.requiredIf && f.requiredIf.field === k) again = true;                              // required marks change
    });
    if (again) render();
    persist();
  } else if (t.dataset && t.dataset.sf && sheet) {
    const k = t.dataset.sf, rec = readSheet(); let again = false;
    steps()[sheet.si].fields.forEach(f => { if (f.optionsBy && f.optionsBy.field === k) { rec[f.key] = ''; again = true; } });
    delete sheet.errs[k]; sheet.rec = rec; if (again) drawSheet();
  }
});
addEventListener('resize', fit);

/* ============================== formBridge — hook for the assistant added in later phases ============================== */
window.formBridge = {
  schema: () => S.schema,
  getValues: () => (S.cur ? { ...S.cur.data } : {}),
  async setValues(values, { ai = true } = {}) {
    if (!S.cur || !editable()) throw new Error('Phiếu không ở trạng thái chỉnh sửa');
    const r = await api.patch(`/updates/${S.cur.id}`, { data: values });
    const { errors, ...u } = r; setCur(u); S.errs = { ...S.errs, ...errors };
    if (ai) Object.keys(values).forEach(k => S.filled.add(k));
    S.view = 'form'; S.tab = 0; render(); return errors;
  },
  goto: i => gotoStep(i),
  /* used by the GovBot adapter (web/js/govbot.js) */
  context: () => ({ screen: S.view === 'form' ? `form.step${S.step + 1}` : S.view, form_id: 'profile', step: S.step + 1, editable: S.view === 'form' && !!S.cur && editable(), role: S.me && S.me.role }),
  isActive: () => !!S.me && S.view !== 'login',
  focusField(key) {
    const el = document.querySelector(`#fbody [data-field="${CSS.escape(key)}"]`);
    if (el) { el.scrollIntoView({ block: 'center' }); el.focus(); }
  },
  async submit() {                                   // the user already confirmed in GovBot; the server still validates strictly
    if (!S.cur || !editable()) throw new Error('Phiếu không ở trạng thái chỉnh sửa');
    await persist();
    const v = await api.get(`/updates/${S.cur.id}/validate`);
    if (!v.valid) { showErrors(v.errors); return { ok: false, errors: v.errors.map(e => ({ field_key: e.key, step: e.step + 1, message: e.message })) }; }
    setCur(await api.post(`/updates/${S.cur.id}/submit`));
    S.step = steps().length - 1; S.errs = {}; S.recErrs = []; render(); toast('Gửi phê duyệt thành công');
    return { ok: true };
  },
};

/* ============================== boot ============================== */
(async function boot() {
  fit(); clock(); setInterval(clock, 30000);
  try { S.me = await api.get('/auth/me'); await loadAll(); await M.load(); S.view = 'home'; } catch (e) { S.view = 'login'; }
  render();
})();
