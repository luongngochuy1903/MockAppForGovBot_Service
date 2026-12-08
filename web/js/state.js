export const S = {
  view: 'login', tab: 0, step: 0,
  me: null, schema: null, official: null,
  updates: [], cur: null,
  errs: {},            // step-1 style field errors  {key: message}
  recErrs: [],         // record-level errors from a failed submit [{step,index,key,message}]
  visited: new Set([0]),
  meetings: [], mtab: 1, mq: '', meeting: null, msch: null,   // sinh hoạt chi bộ
  resolutions: [], res: null, rf: { q: '', status: '', done: '', day: '' },   // học tập nghị quyết
  members: [], member: null, mbq: '', agenda: [],                            // extras
  dues: null, dp: null, inv: null, dwq: '',                                  // đảng phí
  filled: new Set(),   // fields filled by an assistant (shows the "AI điền" badge) - used from phase 3
};
export const steps = () => S.schema.steps;
export const editable = () => !!S.cur && ['draft', 'rejected'].includes(S.cur.status);
export const STATUS = {
  draft: ['Lưu nháp', 'draft'], pending: ['Chờ phê duyệt', 'wait'],
  approved: ['Đã phê duyệt', 'ok'], rejected: ['Bị từ chối', 'bad'],
};
export const fieldsOf = st => st.kind === 'form' ? st.groups.flatMap(g => g.f) : st.fields;
