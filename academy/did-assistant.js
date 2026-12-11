(() => {
  'use strict';
  const frame = document.getElementById('didFrame');
  const status = document.getElementById('didStatus');
  const home = document.getElementById('home');
  const first = document.getElementById('didStart');
  const call = document.getElementById('didCall');
  if (!frame || !status || !home || !first || !call) return;
  const files = {assistant: 'did-assistant-embed.html?v=fast-1', call: 'did-call-embed.html?v=fast-1'};
  let active = null;
  let timer = null;
  let homeWasHidden = home.hidden;
  const retry = document.createElement('button');
  retry.type = 'button';
  retry.textContent = '↻ Повторить подключение';
  retry.hidden = true;
  retry.onclick = () => start(active || 'assistant', true);
  status.insertAdjacentElement('afterend', retry);

  function clearWait() { clearTimeout(timer); timer = null; }
  function stop(message = 'Общение завершено. Выберите помощника.') {
    clearWait();
    active = null;
    retry.hidden = true;
    frame.hidden = true;
    // Unload the only live frame: no hidden calls or microphone sessions.
    if (frame.getAttribute('src') !== 'about:blank') frame.src = 'about:blank';
    first.setAttribute('aria-pressed', 'false');
    call.setAttribute('aria-pressed', 'false');
    status.textContent = message;
  }
  function start(kind, force = false) {
    if (home.hidden || !files[kind]) return;
    if (location.protocol === 'file:') {
      stop('Откройте опубликованный сайт по HTTPS. Разрешите его домен в настройках Embed обоих агентов D-ID.');
      return;
    }
    // A second click must not discard a pending or already connected call.
    if (active === kind && !force) return;
    clearWait();
    active = kind;
    retry.hidden = true;
    frame.hidden = false;
    first.setAttribute('aria-pressed', String(kind === 'assistant'));
    call.setAttribute('aria-pressed', String(kind === 'call'));
    status.textContent = 'Открываю ' + (kind === 'call' ? 'помощника для звонка' : 'виртуального помощника') + '…';
    // Navigate once. Replacing the previous document terminates the old session.
    if (force) {
      const next = files[kind] + '&retry=' + Date.now();
      frame.src = next;
    } else frame.src = files[kind];
    timer = setTimeout(() => {
      if (active !== kind) return;
      status.textContent = 'Ожидаю подключения D-ID. Если окно не открылось, можно повторить подключение. Проверьте также интернет, кредиты D-ID и разрешённый домен: ' + location.origin;
      retry.hidden = false;
    }, 30000);
  }
  first.onclick = () => start('assistant');
  call.onclick = () => start('call');
  document.getElementById('didStop').onclick = () => stop();
  new MutationObserver(() => {
    if (home.hidden === homeWasHidden) return;
    homeWasHidden = home.hidden;
    if (home.hidden) stop();
    else if (!active) start('assistant');
  }).observe(home, {attributes: true, attributeFilter: ['hidden']});
  window.addEventListener('pagehide', () => stop());
  window.addEventListener('pageshow', e => {
    if (e.persisted && !home.hidden && !active) start('assistant');
  });
  window.addEventListener('message', e => {
    if (e.origin !== location.origin || e.source !== frame.contentWindow || e.data?.type !== 'did-embed-status') return;
    if (!active || typeof e.data.message !== 'string') return;
    status.textContent = e.data.message;
    if (e.data.state === 'connected') { clearWait(); retry.hidden = true; }
    if (e.data.state === 'error' || e.data.state === 'fail' || e.data.state === 'closed' || e.data.state === 'disconnected') {
      clearWait(); retry.hidden = false;
    }
  });
  if (!home.hidden) start('assistant');
  else stop();
})();
