(() => {
  'use strict';
  let bound = false;
  let timer;
  let timeout;
  function show(message, state = 'loading') {
    const el = document.getElementById('embedState');
    if (el) el.textContent = message;
    try { parent.postMessage({type: 'did-embed-status', message, state}, location.origin); } catch {}
  }
  function readable(error) {
    return typeof error === 'string' ? error : typeof error?.message === 'string' ? error.message : 'Не удалось подключиться к D-ID. Проверьте интернет, кредиты и разрешённый домен.';
  }
  window.addEventListener('error', e => {
    if (e.target?.tagName === 'SCRIPT') show('Не загрузился скрипт D-ID. Проверьте интернет и блокировщики.', 'error');
    else if (e.message) show('Ошибка запуска D-ID: ' + e.message.slice(0, 240), 'error');
  }, true);
  window.addEventListener('unhandledrejection', e => show('Ошибка D-ID: ' + readable(e.reason).slice(0, 240), 'error'));
  function watch() {
    const api = window.DID_AGENTS_API;
    if (bound || !api?.events?.on) return;
    bound = true;
    clearInterval(timer);
    clearTimeout(timeout);
    api.events.on('connection', ({state}) => {
      const labels = {
        new: 'Интерфейс помощника загружен. Подключаю разговор…',
        connecting: 'D-ID устанавливает соединение…',
        connected: 'Помощник подключён. Можно общаться.',
        fail: 'D-ID не смог подключиться. Проверьте кредиты и домен ' + location.origin + ' в Allowed Domains.',
        disconnected: 'Соединение с D-ID прервано. Можно повторить подключение.',
        closed: 'Общение завершено. Для нового разговора нажмите «Повторить подключение».'
      };
      show(labels[state] || 'Состояние D-ID: ' + state, state);
    });
    api.events.on('error', ({error}) => show('D-ID: ' + readable(error).slice(0, 240), 'error'));
    show('Интерфейс D-ID загружен. Ожидаю соединения; при необходимости нажмите начало общения в окне.');
  }
  window.addEventListener('DOMContentLoaded', () => {
    show('Загружаю помощника D-ID…');
    watch();
    if (!bound) {
      timer = setInterval(watch, 100);
      timeout = setTimeout(() => {
        clearInterval(timer);
        if (!bound) show('Интерфейс D-ID пока не подтвердил готовность. Можно повторить подключение; сообщение сервиса смотрите в его окне.', 'error');
      }, 60000);
    }
  });
  window.addEventListener('pagehide', () => {clearInterval(timer); clearTimeout(timeout);});
})();
