import { S } from './state.js';

export const $ = id => document.getElementById(id);
export const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/* ---------- formatting ---------- */
export const MY = v => /^\d{4}-\d{2}/.test(v || '') ? v.slice(5, 7) + '/' + v.slice(0, 4) : '--';
export const DMY = v => v ? String(v).slice(0, 10).split('-').reverse().join('/') : '--';
export const DT = iso => {
  if (!iso) return '--';
  const d = new Date(iso), p = n => String(n).padStart(2, '0');
  return `${p(d.getHours())}:${p(d.getMinutes())} ${p(d.getDate())}/${p(d.getMonth() + 1)}/${d.getFullYear()}`;
};
export function tpl(t, r) {      // "{org}" "{from|my}" "{dob|dmy}"; empty -> "--"
  return t.replace(/\{(\w+)(?:\|(\w+))?\}/g, (_, k, f) => {
    const v = r[k];
    if (v === undefined || v === null || v === '') return '--';
    return f === 'my' ? MY(v) : f === 'dmy' ? DMY(v) : v;
  });
}
const today = () => new Date().toISOString().slice(0, 10);

/* ---------- schema helpers ---------- */
export function optsFor(f, data) {
  if (f.options) return f.options;
  const ob = f.optionsBy;
  return ob ? (ob.map[data[ob.field]] || ob.default) : [];
}
export function isReq(f, data) {
  if (f.required) return true;
  return !!(f.requiredIf && data[f.requiredIf.field] === f.requiredIf.eq);
}

/* ---------- one form field ---------- */
export function fld(f, val, o) {
  const { attr, data, disabled, err } = o;
  const an = attr === 'df' ? 'data-field' : 'data-sf';
  const id = attr + '_' + f.key, d = disabled ? ' disabled' : '';
  const ai = attr === 'df' && S.filled.has(f.key);
  const cls = ai ? ' ai' : '';
  const bd = ai ? ' <span class="bdg">🤖 AI điền</span>' : '';
  const rq = isReq(f, data) ? ' <em>*</em>' : '';
  const emsg = `<small class="emsg" data-for="${f.key}">${esc(err || '')}</small>`;
  const wrap = (inner, extra = '') => `<div class="f${f.width === 'half' ? ' half' : ''}${err ? ' has-err' : ''}${extra}" data-wrap="${f.key}">${inner}</div>`;

  if (f.type === 'check')
    return wrap(`<label class="cb"><input type="checkbox" id="${id}" ${an}="${f.key}"${val ? ' checked' : ''}${d}> ${f.label}</label>`);
  if (f.type === 'radio')
    return `<div class="radios${err ? ' has-err' : ''}" data-wrap="${f.key}">${f.options.map(o2 =>
      `<label><input type="radio" name="${f.key}" ${an}="${f.key}" value="${esc(o2)}"${val === o2 ? ' checked' : ''}${d}> ${esc(o2)}</label>`).join('')}${emsg}</div>`;

  if (f.type === 'multi') {
    const sel = Array.isArray(val) ? val : [];
    return wrap(`<label>${f.label}${rq}</label><div class="multi">${f.options.map(o2 => `<label class="cb"><input type="checkbox" name="${id}" value="${esc(o2)}"${sel.includes(o2) ? ' checked' : ''}${d}> ${esc(o2)}</label>`).join('')}</div>${emsg}`);
  }
  let inp;
  if (f.type === 'select') {
    const opts = optsFor(f, data);
    const stale = val && !opts.includes(val);
    inp = `<select id="${id}" ${an}="${f.key}" class="${cls}"${d}><option value="">--Chọn--</option>${
      stale ? `<option selected>${esc(val)}</option>` : ''}${opts.map(x => `<option${x === val ? ' selected' : ''}>${esc(x)}</option>`).join('')}</select>`;
  } else if (f.type === 'textarea') {
    inp = `<textarea id="${id}" ${an}="${f.key}" class="${cls}" rows="2"${f.maxLength ? ` maxlength="${f.maxLength}"` : ''}${d}>${esc(val)}</textarea>`;
  } else {
    const ph = ['month', 'date', 'time'].includes(f.type) ? '' : ' placeholder="Nhập ' + f.label.replace(/^\d+\)\s*/, '').toLowerCase() + '"';
    const mx = f.notFuture ? ` max="${f.type === 'month' ? today().slice(0, 7) : today()}"` : '';
    inp = `<input id="${id}" ${an}="${f.key}" class="${cls}" type="${f.type}" value="${esc(val)}"${ph}${mx}${
      f.maxLength && f.type === 'text' ? ` maxlength="${f.maxLength}"` : ''}${f.inputmode ? ` inputmode="${f.inputmode}"` : ''} autocomplete="off"${d}>`;
  }
  return wrap(`<label for="${id}">${f.label}${rq}${bd}</label>${inp}${emsg}`);
}

/* ---------- bottom sheet / dialog / toast ---------- */
export function showSheet(html) { $('shWrap').innerHTML = html; $('shWrap').classList.add('on'); }
export function closeSheet() { $('shWrap').classList.remove('on'); $('shWrap').innerHTML = ''; }
export function dlg(title, body, btns) {
  $('dlgWrap').innerHTML = `<div class="dlg"><div class="dlg-t">${title}</div><button class="sh-x" data-act="dlgclose">✕</button><div class="dlg-b">${body}</div><div class="dlg-f">${btns}</div></div>`;
  $('dlgWrap').classList.add('on');
}
export function closeDlg() { $('dlgWrap').classList.remove('on'); $('dlgWrap').innerHTML = ''; }
let toastT;
export function toast(t, bad) {
  const e = $('ptoast'); e.textContent = t; e.className = 'ptoast on' + (bad ? ' bad' : '');
  clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), 2800);
}

/* ---------- scale the phone to the window ---------- */
export function fit() {
  const ph = $('phone'), sc = $('scaler');
  if (innerWidth <= 480) { sc.style.width = sc.style.height = ''; ph.style.transform = 'none'; return; }
  const z = Math.max(.6, Math.min(1.6, (innerHeight - 8) / 780, (innerWidth - 8) / 400));
  sc.style.width = 400 * z + 'px'; sc.style.height = 780 * z + 'px'; ph.style.transform = 'scale(' + z + ')';
}
