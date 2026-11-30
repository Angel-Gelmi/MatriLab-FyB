/* Only a presentation preference is kept locally. */
try {
  const saved = localStorage.getItem('matrilab-theme');
  document.documentElement.dataset.theme = saved === 'dark' || saved === 'light'
    ? saved : (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
} catch (_) { document.documentElement.dataset.theme = 'light'; }
