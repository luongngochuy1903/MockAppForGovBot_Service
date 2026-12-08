/* Đảng phí — service page, dues checklist, QR payment (simulated bank), pay on behalf of a colleague. */
import { S } from './state.js';
import { api } from './api.js';
import { $, esc, toast } from './ui.js';
import { hdr } from './shared.js';

const p2 = n => String(n).padStart(2, '0');
const money = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + 'VNĐ';
const DT = iso => { const d = new Date(iso); return `${p2(d.getHours())}:${p2(d.getMinutes())} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}`; };
const norm = s => (s || '').toLowerCase().replace(/đ/g, 'd').normalize('NFD').replace(/[̀-ͯ]/g, '');
const initials = n => n.trim().split(/\s+/).slice(-2).map(w => w[0]).join('').toUpperCase();
const picked = () => S.dp.data.items.filter(i => S.dp.picked.has(i.id));
const total = () => picked().reduce((a, i) => a + i.amount, 0);
let deadline = 0;                                   // local ms timestamp when the current QR expires

/* ---------------------------------------------------------------- views */
function vDues() {
  const d = S.dues, owe = d ? d.total_unpaid : 0;
  const svc = (ico, label, act, dis) => `<button class="svc${dis ? ' dis' : ''}" data-act="${act}"><i>${ico}</i><span>${label}</span></button>`;
  return hdr('Đảng phí', { c: 1 }) + `<div class="bwrap"><div class="body">
    <div class="sec duesum ${owe ? 'owe' : 'ok'}"><small>Số đảng phí còn phải nộp</small><b>${d ? money(owe) : '--'}</b>
      <span>${d ? (owe ? `${d.items.filter(i => i.status === 'unpaid').length} tháng chưa nộp` : '✓ Đồng chí đã nộp đủ đảng phí') : ''}</span></div>
    <div class="sec"><div class="dh2">Thu, nộp Đảng phí</div><div class="svcs">
      ${svc('💳', 'Nộp Đảng phí', 'duesPay')}${svc('🤝', 'Nộp hộ Đảng phí', 'duesWho')}</div></div>
  </div></div>`;
}
const wlist = () => {
  const q = norm(S.dwq.trim()), rows = S.members.filter(m => m.id !== S.me.id && (!q || norm(m.name).includes(q)));
  return rows.length ? rows.map(m => `<button class="mem" data-act="duesPayFor" data-id="${m.id}"><span class="av">${esc(initials(m.name))}</span><span class="mi2"><b>${esc(m.name)}</b><small>${esc(m.position)}</small></span><span class="ar">›</span></button>`).join('')
    : '<div style="text-align:center;padding:40px;color:var(--muted)">Không tìm thấy đảng viên</div>';
};
const vWho = () => hdr('Nộp hộ Đảng phí', { c: 1 }) + `<div class="msearch"><input id="dwq" placeholder="🔍 Tìm đảng viên cần nộp hộ" value="${esc(S.dwq)}" autocomplete="off"></div>
  <div class="bwrap"><div class="body" style="padding:6px 0 30px" id="dwlist">${wlist()}</div></div>`;

function vPay() {
  const { data, onBehalf } = S.dp, m = data.member, unpaid = data.items.filter(i => i.status === 'unpaid');
  const rows = data.items.slice().reverse().map(i => i.status === 'unpaid'
    ? `<button class="fee${S.dp.picked.has(i.id) ? ' on' : ''}" data-act="duesToggle" data-id="${i.id}"><span class="cbx"></span><span class="fl"><b>${esc(i.label.replace('Đảng phí ', ''))}</b><small>${esc(i.label)}</small></span><b class="fa">${money(i.amount)}</b></button>`
    : `<div class="fee paid"><span class="cbx ok">✓</span><span class="fl"><b>${esc(i.label.replace('Đảng phí ', ''))}</b><small>${esc(i.label)}</small></span><span class="tag c">Đã nộp</span></div>`).join('');
  return hdr(onBehalf ? 'Nộp hộ Đảng phí' : 'Nộp Đảng phí', { c: 1 }) + `<div class="bwrap"><div class="body">
    <div class="dh">Thông tin khoản nộp</div>
    <div class="sec"><div class="kv2"><span>${onBehalf ? 'Đảng viên được nộp hộ' : 'Tên người nộp'}</span><b>${esc(m.name)}</b></div>
      <div class="kv2"><span>Số thẻ Đảng</span><b>${esc(m.card_no || '--')}</b></div><div class="kv2"><span>Chi bộ trực thuộc</span><b>${esc(m.branch || '--')}</b></div>
      <div class="kv2"><span>Tổng tiền phải nộp:</span><b class="red" id="dtot">${money(total())}</b></div></div>
    <div class="dh">Chi tiết khoản nộp</div>
    ${unpaid.length ? rows : `<div class="sec" style="text-align:center;color:var(--muted)">Đảng viên không có khoản nộp nào</div>${rows}`}
  </div></div><div class="foot"><button class="b-p" id="dpay" data-act="duesCheckout"${total() ? '' : ' disabled'}>Thanh toán</button></div>`;
}

function vQr() {
  const v = S.inv, live = v.status === 'pending';
  const left = Math.max(0, Math.round((deadline - Date.now()) / 1000)), cd = p2(Math.floor(left / 60)) + ':' + p2(left % 60);
  return hdr('Thanh toán', { c: 1 }) + `<div class="bwrap"><div class="body"><div class="sec payinfo"><b>Thông tin thanh toán</b>
    <div class="l2">Mã hóa đơn: <b>${esc(v.code)}</b></div>${v.payee.id !== S.me.id ? `<div class="l2">Nộp hộ cho: <b>${esc(v.payee.name)}</b></div>` : ''}
    <div class="l2">${esc(v.months.join(', '))}</div><div class="red big">${money(v.amount)}</div>
    <div class="l2 mute">🕒 ${live ? 'Giao dịch sẽ hết hạn sau: <b class="red" id="dcd">' + cd + '</b>' : '<b class="red">Giao dịch đã hết hạn hoặc bị hủy</b>'}</div></div>
    <div class="qrbox${live ? '' : ' gone'}"><img src="/api/dues/invoices/${v.id}/qr.svg" alt="Mã QR thanh toán đảng phí">${live ? '' : '<div class="qrx">Mã QR không còn hiệu lực</div>'}</div>
    ${live ? `<a class="lnk dl" href="/api/dues/invoices/${v.id}/qr.svg" download="dang-phi-${esc(v.code.slice(1))}.svg">⬇ Tải xuống mã QR</a>
      <div class="demo"><b>Mô phỏng (demo)</b> — thực tế đồng chí quét mã bằng ứng dụng ngân hàng. Bấm nút dưới để giả lập ngân hàng báo chuyển khoản thành công:<div class="row"><button class="b-p" data-act="duesBank">Chuyển khoản thành công</button></div></div>` : '<div class="row" style="margin:14px 0"><button class="b-p" data-act="duesRetry">Tạo lại mã QR</button></div>'}
  </div></div>${live ? '<div class="foot"><button class="b-o" data-act="duesCancel">Hủy giao dịch</button></div>' : ''}`;
}

function vDone() {
  const v = S.inv;
  return hdr('Kết quả thanh toán', { c: 1 }) + `<div class="bwrap"><div class="body" style="text-align:center"><div class="okc">✓</div><h3 style="color:#15803d">Giao dịch thành công</h3>
    <div class="red big" style="margin:6px 0 14px">${money(v.amount)}</div>
    <div class="sec" style="text-align:left"><div class="kv2"><span>Mã hóa đơn</span><b>${esc(v.code)}</b></div><div class="kv2"><span>Đảng viên</span><b>${esc(v.payee.name)}</b></div>
      <div class="kv2"><span>Khoản nộp</span><b style="text-align:right">${esc(v.months.join(', '))}</b></div><div class="kv2"><span>Thời gian</span><b>${DT(v.paid_at)}</b></div></div></div></div>
    <div class="foot"><button class="b-p" data-act="duesFinish">Hoàn tất</button></div>`;
}

/* ---------------------------------------------------------------- setup */
export function setupDues({ render }) {
  const loadDues = async () => { S.dues = await api.get('/dues'); };
  const startQr = inv => { S.inv = inv; deadline = Date.now() + inv.seconds_left * 1000; S.view = inv.status === 'paid' ? 'duesDone' : 'duesQr'; render(); };
  const openPay = async (memberId, onBehalf) => {
    const data = await api.get('/dues' + (memberId ? '?member_id=' + memberId : ''));
    S.dp = { data, onBehalf, picked: new Set(data.items.filter(i => i.status === 'unpaid').map(i => i.id)) };
    S.view = 'duesPay'; render();
  };

  // 1-second heartbeat: countdown on the QR screen, and every 3 s ask the server whether the bank has confirmed
  let n = 0;
  setInterval(async () => {
    if (S.view !== 'duesQr' || !S.inv || S.inv.status !== 'pending') return;
    const left = Math.max(0, Math.round((deadline - Date.now()) / 1000)), el = $('dcd');
    if (el) el.textContent = p2(Math.floor(left / 60)) + ':' + p2(left % 60);
    if (left === 0 || ++n % 3 === 0) {
      try {
        const v = await api.get('/dues/invoices/' + S.inv.id);
        if (v.status !== 'pending' && S.view === 'duesQr') { S.inv = v; if (v.status === 'paid') { S.view = 'duesDone'; toast('Thanh toán đảng phí thành công'); } render(); }
      } catch (e) { /* transient: next tick retries */ }
    }
  }, 1000);
  document.addEventListener('input', e => { if (e.target.id === 'dwq') { S.dwq = e.target.value; $('dwlist').innerHTML = wlist(); } });

  const acts = {
    async openDues() { await loadDues(); S.view = 'dues'; render(); },
    duesPay() { return openPay(null, false); },
    async duesWho() { S.dwq = ''; if (!S.members.length) S.members = await api.get('/members'); S.view = 'duesWho'; render(); },
    duesPayFor(el) { return openPay(+el.dataset.id, true); },
    duesToggle(el) {                                  // in place, so the list does not jump back to the top
      const id = +el.dataset.id; S.dp.picked.has(id) ? S.dp.picked.delete(id) : S.dp.picked.add(id);
      el.classList.toggle('on', S.dp.picked.has(id)); $('dtot').textContent = money(total()); $('dpay').disabled = !total();
    },
    async duesCheckout() {
      startQr(await api.post('/dues/invoices', { member_id: S.dp.onBehalf ? S.dp.data.member.id : null, fee_ids: [...S.dp.picked] }));
    },
    async duesBank() { startQr(await api.post(`/dues/invoices/${S.inv.id}/confirm`)); toast('Giao dịch thành công'); },
    async duesCancel() { await api.post(`/dues/invoices/${S.inv.id}/cancel`); toast('Đã hủy giao dịch'); await openPay(S.dp.onBehalf ? S.dp.data.member.id : null, S.dp.onBehalf); },
    duesRetry() { return openPay(S.dp.onBehalf ? S.dp.data.member.id : null, S.dp.onBehalf); },
    async duesFinish() { await loadDues(); S.view = 'dues'; render(); },
  };
  const backTo = v => ({ dues: 'home', duesWho: 'dues', duesPay: S.dp && S.dp.onBehalf ? 'duesWho' : 'dues', duesQr: 'duesPay', duesDone: 'dues' })[v];
  return { views: { dues: vDues, duesWho: vWho, duesPay: vPay, duesQr: vQr, duesDone: vDone }, acts, backTo, load: loadDues };
}
