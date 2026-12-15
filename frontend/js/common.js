/**
 * Shared Navigation, Theme Toggle, Global Search Modal, Saved/Recent Drawer,
 * PDF Viewer Modal, Toasts & 3D Tilt
 */

(function initThemeImmediate() {
  const saved = localStorage.getItem('bcs501_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
})();

let _logoOverlayTimer = null;

function ensureLogoOverlay() {
  let overlay = document.getElementById('logo-splash-overlay');
  if (!overlay) {
    overlay = document.createElement('div');
    overlay.id = 'logo-splash-overlay';
    overlay.className = 'logo-splash-overlay';
    overlay.setAttribute('aria-hidden', 'true');
    overlay.innerHTML = `
      <div class="logo-crest-wrap">
        <div class="logo-orbit"></div>
        <div class="logo-orbit-inner"></div>
        <img src="/assets/logo-crest.jpg" alt="BCS501 Software Engineering Logo" class="logo-crest-img" decoding="sync"/>
      </div>
      <div class="logo-splash-label">BCS501 &middot; Software Engineering</div>
    `;
    document.body.appendChild(overlay);
  }
  return overlay;
}

function playLaunchSplash() {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const overlay = ensureLogoOverlay();

  // Pre-decode logo into GPU cache for zero-lag transitions
  const warmImg = new Image();
  warmImg.src = '/assets/logo-crest.jpg';
  if (warmImg.decode) warmImg.decode().catch(() => {});

  // Arriving from another internal page transition (<1s total)
  if (sessionStorage.getItem('bcs501_nav_transition') === '1') {
    sessionStorage.removeItem('bcs501_nav_transition');
    overlay.classList.add('quick', 'active');
    requestAnimationFrame(() => {
      overlay.classList.remove('instant');
      setTimeout(() => {
        overlay.classList.remove('active', 'quick');
      }, reduced ? 40 : 280);
    });
    return;
  }

  // First launch in this browser tab: attractive 1.2s crest intro
  if (!sessionStorage.getItem('bcs501_launched')) {
    sessionStorage.setItem('bcs501_launched', '1');
    overlay.classList.remove('quick');
    overlay.classList.add('active');
    requestAnimationFrame(() => {
      overlay.classList.remove('instant');
      setTimeout(() => {
        overlay.classList.remove('active');
      }, reduced ? 120 : 1200);
    });
  } else {
    overlay.classList.remove('active', 'quick', 'instant');
  }
}

function playLogoTransition(onDone, holdMs = 150) {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced) {
    if (typeof onDone === 'function') onDone();
    return;
  }
  const overlay = ensureLogoOverlay();
  clearTimeout(_logoOverlayTimer);
  overlay.classList.remove('instant');
  overlay.classList.add('quick', 'active');

  // Wait until overlay is opaque (200ms) BEFORE switching section content
  _logoOverlayTimer = setTimeout(() => {
    if (typeof onDone === 'function') onDone();
    _logoOverlayTimer = setTimeout(() => {
      overlay.classList.remove('active', 'quick');
    }, holdMs);
  }, 200);
}

function wireLogoNavigationTransitions() {
  document.addEventListener('click', (e) => {
    const link = e.target.closest('a[href]');
    if (!link) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    if (link.hasAttribute('download') || link.target === '_blank') return;

    const rawHref = link.getAttribute('href');
    if (!rawHref || rawHref.startsWith('mailto:') || rawHref.startsWith('tel:') || rawHref.startsWith('javascript:')) return;

    // In-page hash section click (e.g. #about-section, #modules-section, 01..05 rail)
    if (rawHref.startsWith('#')) {
      const target = document.querySelector(rawHref);
      if (target) {
        e.preventDefault();
        playLogoTransition(() => {
          target.scrollIntoView({ behavior: 'auto', block: 'start' });
        }, 160);
      }
      return;
    }

    // Internal same-origin page navigation
    try {
      const dest = new URL(link.href, window.location.origin);
      if (dest.origin !== window.location.origin) return;
      if (dest.pathname.startsWith('/api/')) return;
      if (dest.pathname === window.location.pathname && dest.search === window.location.search && dest.hash) return;

      e.preventDefault();
      sessionStorage.setItem('bcs501_nav_transition', '1');
      const overlay = ensureLogoOverlay();
      overlay.classList.remove('instant');
      overlay.classList.add('quick', 'active');
      // Wait for logo fade-in to cover current page cleanly before navigating
      setTimeout(() => {
        window.location.href = dest.href;
      }, 240);
    } catch {
      // ignore invalid URLs
    }
  });
}

function showToast(message, duration = 3400) {
  let stack = document.getElementById('toast-stack');
  if (!stack) {
    stack = document.createElement('div');
    stack.id = 'toast-stack';
    stack.className = 'toast-stack';
    document.body.appendChild(stack);
  }
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = message;
  stack.appendChild(el);
  setTimeout(() => {
    el.remove();
  }, duration);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('bcs501_theme', next);
  window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: next } }));
  updateThemeButtonIcon();
}

function updateThemeButtonIcon() {
  const btn = document.getElementById('theme-toggle-btn');
  if (!btn) return;
  const theme = document.documentElement.getAttribute('data-theme') || 'dark';
  btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme');
  btn.title = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
  btn.innerHTML =
    theme === 'dark'
      ? `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`
      : `<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;
}

function renderSharedChrome(activePage) {
  const isAdmin = AuthStore.isAdmin();
  const adminLabel = isAdmin ? 'Admin Panel' : 'Admin';

  const headerHost = document.getElementById('site-header');
  if (headerHost) {
    headerHost.innerHTML = `
      <nav class="site-nav" aria-label="Primary Navigation">
        <div class="container nav-inner">
          <a href="/" class="nav-brand">
            <div class="nav-brand-mark">
              <img src="/assets/logo-crest.jpg" alt="BCS501 Software Engineering Crest" class="nav-brand-logo"/>
            </div>
            <div class="nav-brand-text">
              <span class="nav-brand-code" data-cms="nav_code">BCS501 · VTU</span>
              <span class="nav-brand-name" data-cms="nav_brand">Software Engineering</span>
            </div>
          </a>

          <ul class="nav-links" id="nav-links-menu">
            <li><a href="/" class="${activePage === 'home' ? 'active' : ''}">Home</a></li>
            <li><a href="/pages/modules.html" class="${activePage === 'modules' ? 'active' : ''}">Modules</a></li>
            <li><a href="/pages/papers.html" class="${activePage === 'papers' ? 'active' : ''}">Question Papers</a></li>
            <li><a href="/pages/resources.html" class="${activePage === 'resources' ? 'active' : ''}">Resources</a></li>
          </ul>

          <div class="nav-actions">
            <button type="button" class="icon-btn" id="open-search-btn" aria-label="Global Search (Ctrl+K)" title="Search Notes, Topics & Papers (Ctrl+K)">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/></svg>
            </button>
            <button type="button" class="icon-btn" id="open-saved-btn" aria-label="Saved Bookmarks & Recent" title="Saved Bookmarks & Recently Viewed">
              <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
            </button>
            <button type="button" class="icon-btn" id="theme-toggle-btn" aria-label="Toggle theme"></button>
            <a href="/pages/admin.html" class="nav-account-pill ${activePage === 'admin' ? 'active' : ''}">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
              <span class="label">${adminLabel}</span>
            </a>
            <button type="button" class="icon-btn nav-mobile-toggle" id="mobile-menu-btn" aria-label="Toggle Menu" aria-expanded="false">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
            </button>
          </div>
        </div>
      </nav>
    `;

    updateThemeButtonIcon();
    document.getElementById('theme-toggle-btn')?.addEventListener('click', toggleTheme);
    document.getElementById('open-search-btn')?.addEventListener('click', openSearchModal);
    document.getElementById('open-saved-btn')?.addEventListener('click', openSavedModal);
    document.getElementById('mobile-menu-btn')?.addEventListener('click', () => {
      const menu = document.getElementById('nav-links-menu');
      const expanded = menu.classList.toggle('open');
      document.getElementById('mobile-menu-btn').setAttribute('aria-expanded', String(expanded));
    });
  }

  const footerHost = document.getElementById('site-footer');
  if (footerHost) {
    footerHost.innerHTML = `
      <footer class="site-footer">
        <div class="container footer-inner">
          <div>
            <strong data-cms="footer_title" style="color:var(--primary);font-family:var(--font-display);font-size:1.2rem;">Software Engineering · BCS501</strong>
            <p data-cms="footer_subtitle">Anjuman Institute of Technology and Management · VTU Open Academic Portal</p>
          </div>
          <div style="display:flex;gap:1.25rem;flex-wrap:wrap;">
            <a href="/pages/modules.html">Modules 1–5</a>
            <a href="/pages/papers.html">Question Papers</a>
            <a href="/pages/resources.html">Syllabus & Books</a>
            <a href="/pages/admin.html">Admin Login</a>
          </div>
        </div>
      </footer>
    `;
  }

  injectGlobalModals();
  applySiteContent();
  playLaunchSplash();
  wireLogoNavigationTransitions();
}

async function applySiteContent() {
  try {
    const content = await apiFetch('/api/site-content');
    window.SiteContent = content;
    document.querySelectorAll('[data-cms]').forEach((el) => {
      const key = el.getAttribute('data-cms');
      if (key && Object.prototype.hasOwnProperty.call(content, key)) {
        el.textContent = content[key];
      }
    });
  } catch {
    // keep static fallback text
  }
}

function injectGlobalModals() {
  if (!document.getElementById('search-modal')) {
    const searchModal = document.createElement('div');
    searchModal.id = 'search-modal';
    searchModal.className = 'modal-overlay';
    searchModal.setAttribute('role', 'dialog');
    searchModal.setAttribute('aria-modal', 'true');
    searchModal.setAttribute('aria-labelledby', 'search-modal-title');
    searchModal.innerHTML = `
      <div class="modal-box">
        <div class="modal-header">
          <div>
            <span class="eyebrow">Global Full-Text Search</span>
            <h2 id="search-modal-title" style="font-family:var(--font-display);font-size:1.5rem;color:var(--primary);">Search Notes, Topics & Question Papers</h2>
          </div>
          <button type="button" class="icon-btn" id="close-search-modal" aria-label="Close Search">&times;</button>
        </div>
        <div class="modal-body">
          <input type="search" id="global-search-input" class="input" placeholder="Search e.g. Agile, COCOMO II, SRS, MVC, Cyclomatic Complexity..." autocomplete="off"/>
          <div id="global-search-results" style="margin-top:1.1rem;display:flex;flex-direction:column;gap:0.75rem;">
            <p style="color:var(--muted);font-size:0.9rem;">Type at least 2 characters to search across all BCS501 modules, notes, PYQs, and resources.</p>
          </div>
        </div>
      </div>
    `;
    document.body.appendChild(searchModal);

    document.getElementById('close-search-modal').addEventListener('click', closeSearchModal);
    searchModal.addEventListener('click', (e) => {
      if (e.target === searchModal) closeSearchModal();
    });

    let debounceTimer = null;
    document.getElementById('global-search-input').addEventListener('input', (e) => {
      clearTimeout(debounceTimer);
      const q = e.target.value.trim();
      debounceTimer = setTimeout(() => runGlobalSearch(q), 220);
    });
  }

  if (!document.getElementById('saved-modal')) {
    const savedModal = document.createElement('div');
    savedModal.id = 'saved-modal';
    savedModal.className = 'modal-overlay';
    savedModal.setAttribute('role', 'dialog');
    savedModal.setAttribute('aria-modal', 'true');
    savedModal.innerHTML = `
      <div class="modal-box">
        <div class="modal-header">
          <div>
            <span class="eyebrow">Instant Study Tracker</span>
            <h2 style="font-family:var(--font-display);font-size:1.5rem;color:var(--primary);">Bookmarks &amp; Recently Viewed</h2>
          </div>
          <button type="button" class="icon-btn" id="close-saved-modal" aria-label="Close Saved">&times;</button>
        </div>
        <div class="modal-body" id="saved-modal-body"></div>
      </div>
    `;
    document.body.appendChild(savedModal);
    document.getElementById('close-saved-modal').addEventListener('click', () => savedModal.classList.remove('open'));
    savedModal.addEventListener('click', (e) => {
      if (e.target === savedModal) savedModal.classList.remove('open');
    });
  }

  if (!document.getElementById('pdf-modal')) {
    const pdfModal = document.createElement('div');
    pdfModal.id = 'pdf-modal';
    pdfModal.className = 'modal-overlay';
    pdfModal.setAttribute('role', 'dialog');
    pdfModal.setAttribute('aria-modal', 'true');
    pdfModal.innerHTML = `
      <div class="modal-box" style="width:min(980px, 100%);">
        <div class="modal-header">
          <div>
            <span class="eyebrow">In-Browser Document Viewer</span>
            <h2 id="pdf-modal-title" style="font-family:var(--font-display);font-size:1.4rem;color:var(--primary);">Document</h2>
          </div>
          <div style="display:flex;gap:0.5rem;align-items:center;">
            <a id="pdf-modal-download" href="#" class="btn btn-primary btn-sm" download>Download</a>
            <button type="button" class="icon-btn" id="close-pdf-modal" aria-label="Close Viewer">&times;</button>
          </div>
        </div>
        <div class="modal-body" id="pdf-modal-body">
          <div id="pdf-modal-stage" class="pdf-frame" style="overflow-y:auto;padding:0.75rem;display:flex;flex-direction:column;align-items:center;gap:0.75rem;"></div>
        </div>
      </div>
    `;
    document.body.appendChild(pdfModal);

    const closePdfViewer = () => {
      pdfModal.classList.remove('open');
      const stage = document.getElementById('pdf-modal-stage');
      if (stage) stage.innerHTML = '';
    };

    document.getElementById('close-pdf-modal').addEventListener('click', closePdfViewer);
    pdfModal.addEventListener('click', (e) => {
      if (e.target === pdfModal) closePdfViewer();
    });
  }

  document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      openSearchModal();
    }
    if (e.key === 'Escape') {
      closeSearchModal();
      document.getElementById('saved-modal')?.classList.remove('open');
      const pm = document.getElementById('pdf-modal');
      if (pm && pm.classList.contains('open')) {
        pm.classList.remove('open');
        const stage = document.getElementById('pdf-modal-stage');
        if (stage) stage.innerHTML = '';
      }
    }
  });
}

function openSavedModal() {
  const modal = document.getElementById('saved-modal');
  const body = document.getElementById('saved-modal-body');
  if (!modal || !body) return;

  const bookmarks = BookmarkStore.getAll();
  const recent = getLocalRecent();

  body.innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:1.5rem;">
      <div>
        <h3 style="font-family:var(--font-display);font-size:1.3rem;color:var(--primary);margin-bottom:0.75rem;">Saved Bookmarks (${bookmarks.length})</h3>
        <div style="display:flex;flex-direction:column;gap:0.6rem;">
          ${
            bookmarks.length
              ? bookmarks
                  .map(
                    (b) => `
                  <a href="${escapeHtml(b.url)}" class="topic-item" style="text-decoration:none;padding:0.85rem 1rem;">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                      <strong style="color:var(--primary);font-size:0.9rem;">${escapeHtml(b.title)}</strong>
                      <span class="badge badge-amber">${escapeHtml(b.item_type)}</span>
                    </div>
                  </a>
                `
                  )
                  .join('')
              : `<p style="color:var(--muted);font-size:0.88rem;">No bookmarks yet. Click "Save" on any note, paper, or resource.</p>`
          }
        </div>
      </div>
      <div>
        <h3 style="font-family:var(--font-display);font-size:1.3rem;color:var(--primary);margin-bottom:0.75rem;">Recently Viewed (${recent.length})</h3>
        <div style="display:flex;flex-direction:column;gap:0.6rem;">
          ${
            recent.length
              ? recent
                  .map(
                    (r) => `
                  <a href="${escapeHtml(r.url)}" class="topic-item" style="text-decoration:none;padding:0.85rem 1rem;">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                      <strong style="color:var(--primary);font-size:0.9rem;">${escapeHtml(r.title)}</strong>
                      <span class="badge">${escapeHtml(r.item_type)}</span>
                    </div>
                  </a>
                `
                  )
                  .join('')
              : `<p style="color:var(--muted);font-size:0.88rem;">Open any module or paper to see your recent history here.</p>`
          }
        </div>
      </div>
    </div>
  `;
  modal.classList.add('open');
}

function openSearchModal() {
  const modal = document.getElementById('search-modal');
  if (!modal) return;
  modal.classList.add('open');
  setTimeout(() => document.getElementById('global-search-input')?.focus(), 60);
}

function closeSearchModal() {
  document.getElementById('search-modal')?.classList.remove('open');
}

async function runGlobalSearch(q) {
  const box = document.getElementById('global-search-results');
  if (!box) return;
  if (q.length < 2) {
    box.innerHTML = `<p style="color:var(--muted);font-size:0.9rem;">Enter at least 2 characters to search...</p>`;
    return;
  }
  box.innerHTML = `<p style="color:var(--muted);font-size:0.9rem;">Searching BCS501 repository...</p>`;
  try {
    const data = await apiFetch(`/api/search?q=${encodeURIComponent(q)}`);
    if (!data.results.length) {
      box.innerHTML = `<p style="color:var(--muted);">No matches found for "${escapeHtml(q)}".</p>`;
      return;
    }
    box.innerHTML = data.results
      .map(
        (r) => `
      <a href="${escapeHtml(r.url)}" class="topic-item" style="text-decoration:none;">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.75rem;">
          <strong style="color:var(--primary);">${escapeHtml(r.title)}</strong>
          <span class="badge badge-amber">${escapeHtml(r.kind)}${r.module_number ? ` · Mod ${r.module_number}` : ''}</span>
        </div>
        <p style="font-size:0.86rem;color:var(--muted);">${escapeHtml((r.snippet || '').slice(0, 170))}</p>
      </a>
    `
      )
      .join('');
  } catch (err) {
    box.innerHTML = `<p style="color:var(--danger);">Search error: ${escapeHtml(err.message)}</p>`;
  }
}

let _pdfJsPromise = null;
async function getPdfJsLib() {
  if (!_pdfJsPromise) {
    _pdfJsPromise = import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.7.76/build/pdf.min.mjs').then((lib) => {
      lib.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.7.76/build/pdf.worker.min.mjs';
      return lib;
    });
  }
  return _pdfJsPromise;
}

async function openDocumentViewer(title, viewUrl, downloadUrl, recentMeta = null) {
  const modal = document.getElementById('pdf-modal');
  const stage = document.getElementById('pdf-modal-stage');
  if (!modal || !stage) return;

  document.getElementById('pdf-modal-title').textContent = title;
  document.getElementById('pdf-modal-download').href = downloadUrl || viewUrl;
  modal.classList.add('open');

  if (recentMeta) {
    recordLocalRecent(recentMeta);
  }

  const filePath = (recentMeta && recentMeta.filePath ? recentMeta.filePath : viewUrl).toLowerCase();
  const kind = (recentMeta && recentMeta.kind ? recentMeta.kind : '').toLowerCase();
  const isImage = kind === 'image' || /\.(png|jpe?g|webp|svg)$/i.test(filePath);
  const isOffice = kind === 'ppt' || kind === 'docx' || /\.(pptx?|docx?)$/i.test(filePath);

  if (isImage) {
    stage.innerHTML = `<img src="${escapeHtml(viewUrl)}" alt="${escapeHtml(title)}" style="max-width:100%;height:auto;border-radius:10px;"/>`;
    return;
  }

  if (isOffice) {
    const isPublicHttps = window.location.protocol === 'https:' && !/^(localhost|127\.0\.0\.1)$/i.test(window.location.hostname);
    if (isPublicHttps) {
      const absUrl = new URL(viewUrl, window.location.origin).href;
      const officeSrc = `https://view.officeapps.live.com/op/embed.aspx?src=${encodeURIComponent(absUrl)}`;
      stage.innerHTML = `<iframe src="${escapeHtml(officeSrc)}" title="${escapeHtml(title)}" style="width:100%;height:100%;min-height:62vh;border:0;border-radius:10px;"></iframe>`;
    } else {
      stage.innerHTML = `
        <div style="text-align:center;padding:2.5rem 1.5rem;max-width:46ch;">
          <p style="color:var(--primary);font-family:var(--font-display);font-size:1.5rem;">PowerPoint / Word Document</p>
          <p style="color:var(--muted);margin-top:0.65rem;font-size:0.92rem;">
            Inline Office slide preview works on your public HTTPS site; on localhost, click <strong>Download</strong> above to open in PowerPoint or Word.
          </p>
        </div>
      `;
    }
    return;
  }

  // Render PDF inline onto <canvas> via PDF.js so mobile & desktop browsers NEVER auto-download
  stage.innerHTML = `<p style="color:var(--muted);padding:2rem;">Loading PDF preview...</p>`;
  try {
    const pdfjsLib = await getPdfJsLib();
    const loadingTask = pdfjsLib.getDocument({ url: viewUrl });
    const pdf = await loadingTask.promise;

    if (!modal.classList.contains('open')) return;
    stage.innerHTML = `<div style="font-family:var(--font-mono);font-size:0.76rem;color:var(--muted);align-self:flex-start;">${pdf.numPages} page${pdf.numPages === 1 ? '' : 's'}</div>`;

    const containerWidth = Math.max(280, stage.clientWidth - 28);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    for (let pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
      if (!modal.classList.contains('open')) return;
      const page = await pdf.getPage(pageNum);
      const baseViewport = page.getViewport({ scale: 1 });
      const scale = containerWidth / baseViewport.width;
      const viewport = page.getViewport({ scale });

      const canvas = document.createElement('canvas');
      canvas.width = Math.floor(viewport.width * dpr);
      canvas.height = Math.floor(viewport.height * dpr);
      canvas.style.width = `${Math.floor(viewport.width)}px`;
      canvas.style.height = `${Math.floor(viewport.height)}px`;
      canvas.style.borderRadius = '8px';
      canvas.style.boxShadow = 'var(--shadow-card)';
      stage.appendChild(canvas);

      const ctx = canvas.getContext('2d');
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      await page.render({ canvasContext: ctx, viewport }).promise;
    }
  } catch {
    // Fallback only if PDF.js CDN is unreachable: render <object> or show safe open/download prompt
    stage.innerHTML = `
      <object data="${escapeHtml(viewUrl)}" type="application/pdf" style="width:100%;height:100%;min-height:62vh;border-radius:10px;">
        <div style="text-align:center;padding:2rem;">
          <p style="color:var(--muted);margin-bottom:1rem;">PDF preview is unavailable on this browser.</p>
          <a href="${escapeHtml(downloadUrl || viewUrl)}" class="btn btn-primary btn-sm" download>Download PDF</a>
        </div>
      </object>
    `;
  }
}

function initTiltCards(selector = '.module-tilt-card') {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  document.querySelectorAll(selector).forEach((card) => {
    card.addEventListener('pointermove', (e) => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const rx = ((y / rect.height) - 0.5) * -9;
      const ry = ((x / rect.width) - 0.5) * 9;
      card.style.setProperty('--mx', `${x}px`);
      card.style.setProperty('--my', `${y}px`);
      card.style.transform = `perspective(950px) rotateX(${rx}deg) rotateY(${ry}deg) translateY(-4px)`;
    });
    card.addEventListener('pointerleave', () => {
      card.style.transform = '';
    });
  });
}

function toggleBookmarkItem(itemType, itemId, title, url) {
  const saved = BookmarkStore.toggle(itemType, itemId, title, url);
  showToast(saved ? `Bookmarked "${title}"` : `Removed "${title}" from bookmarks`);
  return saved;
}

window.renderSharedChrome = renderSharedChrome;
window.showToast = showToast;
window.openDocumentViewer = openDocumentViewer;
window.initTiltCards = initTiltCards;
window.toggleBookmarkItem = toggleBookmarkItem;
window.openSearchModal = openSearchModal;
window.openSavedModal = openSavedModal;
window.applySiteContent = applySiteContent;
window.playLogoTransition = playLogoTransition;
