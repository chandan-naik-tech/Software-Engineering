/**
 * Home Page Logic: GSAP ScrollTrigger Reveals, Live Stats, Continue Banner,
 * 5 Module 3D Tilt Cards, and Announcements.
 */
document.addEventListener('DOMContentLoaded', async () => {
  renderSharedChrome('home');

  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduced && window.gsap) {
    if (window.ScrollTrigger) {
      gsap.registerPlugin(ScrollTrigger);
    }
    gsap.from('.hero-copy > *', {
      y: 26,
      opacity: 0,
      duration: 0.85,
      stagger: 0.1,
      ease: 'power3.out',
    });

    gsap.utils.toArray('.reveal-section').forEach((sec) => {
      gsap.from(sec, {
        y: 32,
        opacity: 0,
        duration: 0.8,
        ease: 'power2.out',
        scrollTrigger: {
          trigger: sec,
          start: 'top 84%',
          once: true,
        },
      });
    });
  }

  const sections = ['hero-section', 'overview-section', 'about-section', 'modules-section', 'faculty-section'];
  const railLinks = document.querySelectorAll('.hero-index-rail a');
  window.addEventListener('scroll', () => {
    const pos = window.scrollY + window.innerHeight * 0.35;
    let activeIdx = 0;
    sections.forEach((id, idx) => {
      const el = document.getElementById(id);
      if (el && el.offsetTop <= pos) activeIdx = idx;
    });
    railLinks.forEach((a, idx) => a.classList.toggle('active', idx === activeIdx));
  }, { passive: true });

  await Promise.all([loadStats(), loadContinueShortcut(), loadHomeModules(), loadAnnouncements()]);
});

async function loadStats() {
  try {
    const stats = await apiFetch('/api/stats');
    const set = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };
    set('stat-modules', stats.modules);
    set('stat-notes', stats.notes);
    set('stat-papers', stats.papers);
    set('stat-resources', stats.resources);
  } catch {
    // ignore transient error
  }
}

async function loadContinueShortcut() {
  const banner = document.getElementById('continue-banner');
  if (!banner) return;

  const items = getLocalRecent();
  if (items && items.length) {
    const latest = items[0];
    document.getElementById('continue-title').textContent = latest.title;
    document.getElementById('continue-type').textContent = `${latest.item_type.toUpperCase()} · Recently Viewed`;
    document.getElementById('continue-link').href = latest.url || '/pages/modules.html';
    banner.style.display = 'flex';
  }
}

async function loadHomeModules() {
  const grid = document.getElementById('home-modules-grid');
  if (!grid) return;

  try {
    const modules = await apiFetch('/api/modules');

    grid.innerHTML = modules
      .map((m) => `
        <a href="/pages/modules.html?module=${m.module_number}" class="glass-card module-tilt-card">
          <div>
            <div class="module-card-top">
              <span class="module-num">0${m.module_number}</span>
              <span class="badge">${m.hours} Hrs</span>
            </div>
            <h3 class="module-card-title" style="margin-top:0.75rem;">${escapeHtml(m.title)}</h3>
            <p class="module-card-sub" style="margin-top:0.45rem;">${escapeHtml(m.subtitle || m.description.slice(0, 95))}</p>
          </div>
          <div class="module-card-meta">
            <span>${m.notes.length} Uploaded Material${m.notes.length === 1 ? '' : 's'}</span>
            <span style="color:var(--primary);font-weight:600;">Open &rarr;</span>
          </div>
        </a>
      `)
      .join('');

    initTiltCards('#home-modules-grid .module-tilt-card');
  } catch (err) {
    grid.innerHTML = `<p style="color:var(--muted);">Could not load modules: ${escapeHtml(err.message)}</p>`;
  }
}

async function loadAnnouncements() {
  const host = document.getElementById('home-announcements');
  if (!host) return;
  try {
    const items = await apiFetch('/api/announcements');
    if (!items.length) {
      host.innerHTML = `<div class="glass-card" style="padding:1.5rem;"><p style="color:var(--muted);">No announcements posted yet. Notices added by Admin will appear here.</p></div>`;
      return;
    }
    host.innerHTML = items
      .slice(0, 4)
      .map(
        (a) => `
      <article class="glass-card announcement-card">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
          <span class="badge ${a.is_pinned ? 'badge-amber' : ''}">${escapeHtml(a.tag)}${a.is_pinned ? ' · Pinned' : ''}</span>
          <span style="font-size:0.74rem;color:var(--muted);">${new Date(a.created_at).toLocaleDateString()}</span>
        </div>
        <h3 style="font-family:var(--font-display);font-size:1.35rem;color:var(--primary);line-height:1.2;">${escapeHtml(a.title)}</h3>
        <p style="font-size:0.9rem;color:var(--muted);">${escapeHtml(a.body)}</p>
      </article>
    `
      )
      .join('');
  } catch {
    host.innerHTML = `<p style="color:var(--muted);">Unable to fetch announcements.</p>`;
  }
}
