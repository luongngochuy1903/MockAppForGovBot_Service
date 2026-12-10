/* GovBot for this app: loads the chat widget. That is all the integration there is.
 *
 * The widget is served by the `dropin-govbot` pip package (govbot.host.mount); without it this file does nothing.
 * It knows nothing about this app's forms: the assistant side (the LLM and its knowledge of this app's API) does the work,
 * and when it answers the widget fires `govbot:changed`, so this app can reload what it shows (window.hostApp.reload). */
(async function start() {
  try {
    const { init } = await import('/govbot/widget.js');
    // With a GovBot gateway configured on the server (GOVBOT_GATEWAY_URL + GOVBOT_SECRET_KEY) the widget talks to it,
    // authenticating with a short-lived token that THIS app's backend hands out to the signed-in user.
    // Otherwise it runs a local demo that only echoes what you type, so the app works with or without a gateway.
    const st = await fetch('/api/govbot/status').then(r => (r.ok ? r.json() : { enabled: false })).catch(() => ({ enabled: false }));
    const gateway = st.enabled ? {
      url: st.gatewayUrl,
      getToken: async () => {
        const r = await fetch('/api/govbot/token');
        if (!r.ok) throw new Error('token ' + r.status);
        return (await r.json()).token;
      },
    } : undefined;
    const bot = init({ gateway, container: document.getElementById('phone'), isActive: () => window.hostApp.isActive() });
    console.info(gateway ? '[GovBot] using the gateway at ' + st.gatewayUrl : '[GovBot] no gateway configured: local demo');
    addEventListener('app:render', () => bot.refresh());
    bot.element.addEventListener('govbot:changed', () => window.hostApp.reload().catch(e => console.warn('reload failed', e)));
    bot.refresh();
    window.govbot = bot;
  } catch (e) {
    console.info('GovBot is not installed on the server (pip install dropin-govbot); running without the assistant.');
  }
})();
