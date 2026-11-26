(() => {
  const current = document.body.dataset.page || '';
  const navMap = {home: 'home', studio: 'studio', dataset_page: 'dataset', pipeline_page: 'pipeline', tensorflow_page: 'tensorflow', about: 'about'};
  const active = navMap[current];
  document.querySelectorAll('[data-nav]').forEach(link => {
    if (link.dataset.nav === active) { link.classList.add('active'); link.setAttribute('aria-current', 'page'); }
  });
  const menuButton = document.getElementById('mobileMenu');
  const nav = document.getElementById('mainNav');
  menuButton?.addEventListener('click', () => {
    const open = menuButton.getAttribute('aria-expanded') !== 'true';
    menuButton.setAttribute('aria-expanded', String(open)); nav?.classList.toggle('open', open);
  });
  nav?.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
    nav.classList.remove('open'); menuButton?.setAttribute('aria-expanded', 'false');
  }));
  const toast = (message, kind = 'info') => {
    const stack = document.getElementById('toastStack'); if (!stack) return;
    const element = document.createElement('div'); element.className = `toast ${kind}`; element.textContent = message;
    stack.append(element); window.setTimeout(() => element.remove(), 4200);
  };
  window.ArtifactAugment = {toast, escape: value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]))};
  const compare = document.getElementById('heroCompareSlider');
  compare?.addEventListener('input', () => {
    const after = document.getElementById('heroPhotoAfter');
    if (after) after.style.clipPath = `inset(0 ${100 - Number(compare.value)}% 0 0)`;
  });
  const numberFormat = new Intl.NumberFormat();
  const animateStat = (element, value) => {
    const target = Math.max(0, Number(value) || 0);
    const from = Number(element.dataset.count ?? 0);
    element.dataset.count = String(target);
    if (from === target || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      element.textContent = numberFormat.format(target);
      return;
    }
    element.classList.remove('counting');
    void element.offsetWidth;
    element.classList.add('counting');
    const start = performance.now(), duration = 420;
    const tick = now => {
      const progress = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = numberFormat.format(Math.round(from + (target - from) * eased));
      if (progress < 1) requestAnimationFrame(tick);
      else element.textContent = numberFormat.format(target);
    };
    requestAnimationFrame(tick);
  };
  async function updateStats() {
    const targets = document.querySelectorAll('[data-stat]'); if (!targets.length) return;
    try {
      const response = await fetch('/api/stats'); if (!response.ok) throw new Error('Could not read workspace statistics.');
      const stats = await response.json();
      targets.forEach(el => animateStat(el, stats[el.dataset.stat] ?? 0));
      const note = document.getElementById('statsNote');
      if (note && stats.is_empty) note.textContent = 'No images yet · add a source to begin';
    } catch (error) { if (window.ArtifactAugment) toast(error.message, 'error'); }
  }
  updateStats();
  window.addEventListener('artifactaugment:stats-updated', updateStats);
  document.querySelectorAll('.reveal').forEach((element, index) => {
    element.style.animationDelay = `${Math.min(index * 60, 420)}ms`;
  });
})();
