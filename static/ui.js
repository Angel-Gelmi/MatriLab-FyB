const themeButton = document.getElementById('theme-toggle');
const selectPage = document.getElementById('select-page');
const studentNav = document.querySelector('.student-nav');
function initializeSchedule() {
  const expand = document.getElementById('expand-calendar');
  if (expand) {
    const expanded = document.body.classList.contains('calendar-expanded');
    expand.textContent = expanded ? 'Volver a matrícula' : 'Ampliar horario';
    expand.setAttribute('aria-pressed', String(expanded));
  }
const courseDetail = document.getElementById('course-detail');
if (courseDetail) {
  let selectedCourseForm = null;
  const cards = [...document.querySelectorAll('#course-list .timetable-cell')];
  cards.forEach(form => {
    const button = form.querySelector('.course-block');
    const hue = [...(form.dataset.courseCode || '')].reduce((sum, char) => sum + char.charCodeAt(0), 0) % 4;
    form.dataset.tone = hue;
    button.addEventListener('click', event => {
      event.preventDefault();
      selectedCourseForm = form;
      document.getElementById('course-detail-add').disabled = form.dataset.canAdd !== '1';
      const content = document.getElementById('course-detail-content');
      content.replaceChildren();
      [...button.children].forEach(child => {
        if (child.textContent.trim() === '+ Agregar') return;
        const line = document.createElement(child.tagName === 'STRONG' ? 'h3' : 'p');
        line.textContent = child.textContent;
        content.append(line);
      });
      const extra = document.createElement('p');
      extra.textContent = `Modalidad: ${form.dataset.mode} · Cupo total: ${form.dataset.capacity}`;
      content.append(extra);
      courseDetail.showModal();
    });
  });
  courseDetail.querySelectorAll('[data-close-detail]').forEach(button => button.addEventListener('click', () => courseDetail.close()));
  document.getElementById('course-detail-add').addEventListener('click', () => {
    if (!selectedCourseForm || selectedCourseForm.dataset.canAdd !== '1') return;
    courseDetail.close();
    selectedCourseForm.requestSubmit();
  });
  const search = document.getElementById('schedule-search');
  const mode = document.getElementById('schedule-mode');
  const day = document.getElementById('schedule-day');
  const state = document.getElementById('schedule-state');
  function filterSchedule() {
    const term = search.value.trim().toLocaleLowerCase('es');
    let count = 0;
    cards.forEach(card => {
      card.hidden = !card.textContent.toLocaleLowerCase('es').includes(term) ||
        (mode.value && card.dataset.mode !== mode.value) || (day.value && card.dataset.day !== day.value) ||
        (state.value === 'selected' && !card.classList.contains('chosen')) ||
        (state.value === 'few' && !card.classList.contains('few-places')) ||
        (state.value === 'available' && (card.classList.contains('chosen') || card.dataset.conflict === '1')) ||
        (state.value === 'blocked' && card.dataset.conflict !== '1');
      if (!card.hidden) count++;
    });
    document.querySelectorAll('#course-list .timetable-room').forEach(room => {
      room.hidden = ![...room.querySelectorAll('.timetable-cell')].some(card => !card.hidden);
    });
    document.getElementById('schedule-results').textContent = `${count} horarios encontrados`;
  }
  search.addEventListener('input', filterSchedule);
  mode.addEventListener('change', filterSchedule);
  day.addEventListener('change', filterSchedule);
  state.addEventListener('change', filterSchedule);
  document.getElementById('schedule-clear').addEventListener('click', () => {
    search.value = ''; mode.value = ''; day.value = ''; state.value = ''; filterSchedule();
  });
}
}
initializeSchedule();
if (studentNav) {
  const screens = {
    contenido: ['Elige tus laboratorios', 'Consulta vacantes, elige tus laboratorios y arma tu horario.'],
    'mi-horario': ['Mi horario', 'Consulta tus cursos y sus horarios.'],
    oferta: ['Laboratorios', 'Consulta la oferta publicada y sus vacantes.'],
    'mi-seleccion': ['Mis reservas', 'Revisa tu selección y confirma tu matrícula antes del vencimiento.'],
    configuracion: ['Configuración', 'Actualiza la contraseña de tu cuenta.']
  };
  function showStudentScreen(focus = false) {
    const key = location.hash.slice(1) in screens ? location.hash.slice(1) : 'contenido';
    document.body.dataset.studentScreen = key;
    document.body.classList.toggle('schedule-workspace', ['contenido', 'oferta'].includes(key));
    document.querySelectorAll('[data-student-panel]').forEach(panel => {
      panel.hidden = !panel.dataset.studentPanel.split(' ').includes(key);
      if (!panel.hidden && panel.tagName === 'DETAILS') panel.open = true;
    });
    document.querySelector('[data-student-layout]').hidden = !['contenido', 'oferta', 'mi-seleccion'].includes(key);
    studentNav.querySelectorAll('a').forEach(link => {
      if (link.hash === '#' + key) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    });
    const heading = document.querySelector('[data-student-heading]');
    heading.querySelector('h1').textContent = screens[key][0];
    heading.querySelector('h1 + p').textContent = screens[key][1];
    if (focus) {
      heading.setAttribute('tabindex', '-1'); heading.focus({preventScroll: true});
      window.scrollTo(0, 0);
    }
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || !(link.hash.slice(1) in screens)) return;
    event.preventDefault();
    history.pushState(null, '', link.hash);
    showStudentScreen(true);
  });
  window.addEventListener('hashchange', () => showStudentScreen(true));
  window.addEventListener('popstate', () => showStudentScreen(true));
  showStudentScreen();
}
if (selectPage) {
  const rows = [...document.querySelectorAll('input[name=selected][form=bulk-delete]')];
  selectPage.addEventListener('change', () => rows.forEach(row => { row.checked = selectPage.checked; }));
  rows.forEach(row => row.addEventListener('change', () => {
    selectPage.checked = rows.length > 0 && rows.every(item => item.checked);
    selectPage.indeterminate = rows.some(item => item.checked) && !selectPage.checked;
  }));
}
function syncTheme() {
  const dark = document.documentElement.dataset.theme === 'dark';
  if (themeButton) { themeButton.textContent = dark ? 'Tema claro' : 'Tema oscuro'; themeButton.setAttribute('aria-pressed', String(dark)); }
}
syncTheme();
themeButton?.addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = theme;
  try { localStorage.setItem('matrilab-theme', theme); } catch (_) { /* Preference remains for this page. */ }
  syncTheme();
});
const navButton = document.getElementById('nav-toggle');
const navLinks = document.getElementById('nav-links');
if (navButton && navLinks) {
  function foldNav() { const folded = matchMedia('(max-width: 900px)').matches; navLinks.hidden = folded; navButton.setAttribute('aria-expanded', String(!folded)); document.body.classList.remove('nav-collapsed'); navButton.textContent = folded ? 'Menú' : 'Menú de administración'; }
  foldNav(); matchMedia('(max-width: 900px)').addEventListener('change', foldNav);
  navButton.addEventListener('click', () => { navLinks.hidden = !navLinks.hidden; navButton.setAttribute('aria-expanded', String(!navLinks.hidden)); document.body.classList.toggle('nav-collapsed',navLinks.hidden && !matchMedia('(max-width: 900px)').matches); navButton.textContent=navLinks.hidden?'Menú':'Menú de administración'; });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && !navLinks.hidden && matchMedia('(max-width: 900px)').matches) { navLinks.hidden = true; navButton.setAttribute('aria-expanded','false'); navButton.focus(); } });
}
document.querySelectorAll('[data-search]').forEach(input => {
  const target = document.getElementById(input.dataset.search);
  if (!target) return;
  const status = document.createElement('p'); status.setAttribute('role','status'); status.className='search-status'; input.closest('label').after(status);
  input.addEventListener('input', () => {
    const term = input.value.trim().toLocaleLowerCase('es'); let count=0;
    target.querySelectorAll('[data-search-item]').forEach(item => { item.hidden = !item.textContent.toLocaleLowerCase('es').includes(term); if (!item.hidden) count++; });
    status.textContent = term ? `${count} ${count === 1 ? 'resultado encontrado' : 'resultados encontrados'}` : '';
  });
});
document.querySelectorAll('[data-upload]').forEach(form => {
  const file = form.querySelector('input[type=file]'), zone=form.querySelector('.dropzone');
  function showFile() { const selected=file.files[0]; form.querySelector('[data-file-info]').textContent=selected ? `${selected.name} · ${(selected.size/1024).toFixed(0)} KB` : 'Selecciona un archivo .xlsx'; file.setCustomValidity(selected && selected.size>10*1024*1024 ? 'El archivo supera los 10 MB.' : ''); }
  file.addEventListener('change',showFile);
  zone.addEventListener('dragover',e=>{e.preventDefault();zone.classList.add('dragging');});
  zone.addEventListener('dragleave',()=>zone.classList.remove('dragging'));
  zone.addEventListener('drop',e=>{e.preventDefault();zone.classList.remove('dragging');if(e.dataTransfer.files.length){file.files=e.dataTransfer.files;showFile();}});
  form.addEventListener('submit',()=>{form.querySelector('[data-upload-state]').textContent='Procesando el Excel. Espera el resultado de la revisión…';});
});
document.querySelectorAll('input[type=password]').forEach(input => {
  const button=document.createElement('button');button.type='button';button.className='password-toggle';button.textContent='Mostrar contraseña';button.setAttribute('aria-pressed','false');
  button.addEventListener('click',()=>{const show=input.type==='password';input.type=show?'text':'password';button.textContent=show?'Ocultar contraseña':'Mostrar contraseña';button.setAttribute('aria-pressed',String(show));});
  // Keep the visibility button out of the field's accessible label.
  (input.closest('label') || input).after(button);
});
document.querySelectorAll('form[data-dirty]').forEach(form => {
  let dirty=false;form.addEventListener('input',()=>{dirty=true;});form.addEventListener('submit',()=>{dirty=false;});
  window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
});
document.querySelectorAll('form[method=post]').forEach(form => {
  form.addEventListener('submit',e=>{
    if(form.dataset.confirm && !window.confirm(form.dataset.confirm)){e.preventDefault();return;}
    if(form.dataset.submitting){e.preventDefault();return;}
    form.dataset.submitting='true';form.setAttribute('aria-busy','true');
    // Preserve successful submitter names and values for server-side actions.
    form.querySelectorAll('button:not([type=button])').forEach(button=>button.setAttribute('aria-disabled','true'));
  });
});
window.addEventListener('pageshow',()=>document.querySelectorAll('form[data-submitting]').forEach(form=>{delete form.dataset.submitting;form.removeAttribute('aria-busy');form.querySelectorAll('[aria-disabled]').forEach(b=>b.removeAttribute('aria-disabled'));}));
document.querySelectorAll('[data-print]').forEach(button=>button.addEventListener('click',()=>window.print()));

// Refresh server-rendered enrollment fragments, preserving the authoritative validations.
if (studentNav) {
  let updatingSelection = false;
  const setFeedback = message => {
    document.getElementById('selection-feedback').textContent = message;
  };
  function fitSelection() {
    const confirmation = document.querySelector('#selection-content > form');
    if (confirmation) document.getElementById('selection-content').after(confirmation);
    const header = document.querySelector('.topbar').getBoundingClientRect().height;
    const nav = getComputedStyle(studentNav).position === 'sticky' ? studentNav.getBoundingClientRect().height : 0;
    document.documentElement.style.setProperty('--selection-top', `${header + nav + 8}px`);
  }
  new ResizeObserver(fitSelection).observe(document.querySelector('.topbar'));
  window.addEventListener('resize', fitSelection);
  fitSelection();
  document.addEventListener('click', event => {
    if (event.target.closest('#expand-calendar')) {
      const expanded = document.body.classList.toggle('calendar-expanded');
      const button = document.getElementById('expand-calendar');
      button.textContent = expanded ? 'Volver a matrícula' : 'Ampliar horario';
      button.setAttribute('aria-pressed', String(expanded));
      return;
    }
    const toggle = event.target.closest('#selection-toggle');
    if (!toggle) return;
    const content = document.getElementById('selection-content');
    content.hidden = !content.hidden;
    toggle.setAttribute('aria-expanded', String(!content.hidden));
    toggle.textContent = content.hidden ? 'Expandir' : 'Contraer';
  });
  document.addEventListener('submit', async event => {
    const form = event.target;
    const path = new URL(form.action, location.href).pathname;
    if (!/^\/(agregar|quitar)\/\d+$/.test(path)) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    if (updatingSelection) return;
    updatingSelection = true;
    const panel = document.getElementById('mi-seleccion');
    panel.setAttribute('aria-busy', 'true');
    setFeedback('Actualizando selección…');
    const position = {x: window.scrollX, y: window.scrollY};
    const collapsed = document.getElementById('selection-content').hidden;
    const filters = ['schedule-search', 'schedule-mode', 'schedule-day', 'schedule-state'].map(id => [id, document.getElementById(id).value]);
    const scrolls = [...document.querySelectorAll('.timetable-scroll')].map(el => [el.scrollLeft, el.scrollTop]);
    const offerScroll = document.getElementById('course-list').scrollTop;
    const offerLeft = document.getElementById('course-list').scrollLeft;
    try {
      let response = await fetch(form.action, {method:'POST', body:new FormData(form), credentials:'same-origin'});
      let doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const confirmation = doc.querySelector('form input[name="confirm"][value="si"]')?.form;
      if (confirmation) {
        if (!window.confirm(doc.querySelector('main section p').textContent)) { setFeedback('Operación cancelada.'); return; }
        response = await fetch(form.action, {method:'POST', body:new FormData(confirmation), credentials:'same-origin'});
        doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      }
      if (!response.ok || !doc.querySelector('#mi-seleccion')) throw new Error('No se pudo actualizar la selección. Comprueba tu conexión o vuelve a iniciar sesión.');
      for (const selector of ['#mi-seleccion', '#oferta', '#mi-horario', '.metrics', '.schedule-filters']) {
        const current = document.querySelector(selector), next = doc.querySelector(selector);
        const hidden = current.hidden;
        current.replaceWith(next);
        next.hidden = hidden;
      }
      initializeSchedule();
      fitSelection();
      filters.forEach(([id, value]) => { document.getElementById(id).value = value; });
      document.getElementById('schedule-search').dispatchEvent(new Event('input'));
      if (collapsed) document.getElementById('selection-toggle').click();
      document.querySelectorAll('.timetable-scroll').forEach((el, i) => { if (scrolls[i]) { el.scrollLeft = scrolls[i][0]; el.scrollTop = scrolls[i][1]; } });
      document.getElementById('course-list').scrollTop = offerScroll;
      document.getElementById('course-list').scrollLeft = offerLeft;
      document.querySelector('#mi-horario [data-print]').addEventListener('click', () => window.print());
      setFeedback([...doc.querySelectorAll('main > .notice')].map(el => el.textContent).join(' ') || 'Selección actualizada.');
      window.scrollTo(position.x, position.y);
    } catch (error) {
      setFeedback(error.message + ' Si la operación llegó al servidor, actualiza la página para comprobarla antes de repetirla.');
    } finally {
      updatingSelection = false;
      document.getElementById('mi-seleccion').removeAttribute('aria-busy');
    }
  }, true);
}
