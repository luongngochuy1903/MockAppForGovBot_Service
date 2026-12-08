/* GovBot host integration for this app: adapts window.formBridge to the GovBot adapter contract and loads the widget.
 * The widget is served by the `dropin-govbot` pip package (govbot.host.mount); without it this file does nothing. */
const FORM_ID = 'profile';
const clean = l => String(l || '').replace(/^\d+\)\s*/, '');

/** The simple ("form") steps of the profile as one GovBot form. List steps (work history, family ...) are not exposed yet. */
function describeForms() {
  const fields = [], steps = [];
  window.formBridge.schema().steps.forEach((st, i) => {
    if (st.kind !== 'form') return;
    steps.push({ step: i + 1, title: st.title });
    st.groups.forEach(g => g.f.forEach(f => fields.push({
      key: f.key, label: clean(f.label), type: f.type, required: !!f.required, step: i + 1,
      ...(Array.isArray(f.options) && !f.optionsBy ? { options: f.options } : {}),
    })));
  });
  return { forms: [{ id: FORM_ID, title: 'Cập nhật thông tin đảng viên', steps, fields }] };
}

const adapter = {
  describeForms,
  getValues: () => window.formBridge.getValues(),
  async setValues(_form, values) { return { errors: (await window.formBridge.setValues(values)) || {} }; },
  goto: (_form, step) => window.formBridge.goto(step - 1),
  focus: (_form, key) => window.formBridge.focusField(key),
  submit: () => window.formBridge.submit(),
  getContext: () => window.formBridge.context(),
  isActive: () => window.formBridge.isActive(),
};

(async function start() {
  try {
    const { init } = await import('/govbot/widget.js');
    // With a GovBot gateway configured on the server (GOVBOT_GATEWAY_URL + GOVBOT_SECRET_KEY) the widget talks to it,
    // authenticating with a short-lived token that THIS app's backend hands out to the signed-in user.
    // Otherwise it runs on the built-in mock, so the app works with or without a gateway.
    const st = await fetch('/api/govbot/status').then(r => (r.ok ? r.json() : { enabled: false })).catch(() => ({ enabled: false }));
    const gateway = st.enabled ? {
      url: st.gatewayUrl,
      getToken: async () => {
        const r = await fetch('/api/govbot/token');
        if (!r.ok) throw new Error('token ' + r.status);
        return (await r.json()).token;
      },
    } : undefined;
    const bot = init({ adapter, gateway, container: document.getElementById('phone') });
    console.info(gateway ? '[GovBot] using the gateway at ' + st.gatewayUrl : '[GovBot] no gateway configured: using the built-in mock');
    addEventListener('app:render', () => bot.refresh());
    bot.refresh();
    window.govbot = bot;
  } catch (e) {
    console.info('GovBot is not installed on the server (pip install dropin-govbot); running without the assistant.');
  }
})();
