// El navegador decide si muestra el aviso y su texto al cerrar o abandonar la página.
(() => {
  let saving = false;
  document.addEventListener('submit', (event) => {
    const form = event.target;
    if (!(form instanceof HTMLFormElement)) return;
    const url = new URL(form.action, window.location.href);
    if (url.origin === window.location.origin && url.pathname !== '/logout') {
      saving = true;
      window.setTimeout(() => { saving = false; }, 1000);
    }
  });
  window.addEventListener('beforeunload', (event) => {
    if (saving || !document.querySelector('#mi-seleccion .timer')) return;
    event.preventDefault();
    event.returnValue = '';
  });
})();
