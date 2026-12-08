export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : (detail && detail.message) || 'Lỗi không xác định');
    this.status = status; this.detail = detail;
  }
}
async function call(method, url, body) {
  const r = await fetch('/api' + url, {
    method, credentials: 'same-origin',
    headers: body === undefined ? {} : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  let j = null;
  try { j = await r.json(); } catch (e) { /* empty body */ }
  if (!r.ok) throw new ApiError(r.status, j && j.detail !== undefined ? j.detail : 'Lỗi máy chủ (' + r.status + ')');
  return j;
}
export const api = {
  get: u => call('GET', u), post: (u, b) => call('POST', u, b === undefined ? {} : b),
  patch: (u, b) => call('PATCH', u, b), put: (u, b) => call('PUT', u, b), del: u => call('DELETE', u),
};
