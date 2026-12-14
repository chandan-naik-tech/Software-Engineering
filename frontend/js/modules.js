/**
 * Modules Page: 5-Module Switcher, 3D Tilt Overview, and Admin-uploaded Notes/Slides/Links.
 */
let allModules = [];
let activeModuleNumber = 1;

document.addEventListener('DOMContentLoaded', async () => {
  renderSharedChrome('modules');

  const params = new URLSearchParams(window.location.search);
  const reqMod = parseInt(params.get('module') || '1', 10);
  if (reqMod >= 1 && reqMod <= 5) activeModuleNumber = reqMod;

  await loadModulesWorkspace();
});

async function loadModulesWorkspace() {
  try {
    allModules = await apiFetch('/api/modules');
    renderModuleCardsBar();
    renderModuleSidebar();
    renderActiveModule();
  } catch (err) {
    document.getElementById('module-detail-host').innerHTML = `<p style="color:var(--danger);">Failed to load modules: ${escapeHtml(err.message)}</p>`;
  }
}

function renderModuleCardsBar() {
  const bar = document.getElementById('modules-tilt-overview');
  if (!bar) return;
  bar.innerHTML = allModules
    .map((m) => {
      const active = m.module_number === activeModuleNumber;
      return `
        <button type="button" class="glass-card module-tilt-card" data-mod="${m.module_number}"
          style="text-align:left;cursor:pointer;${active ? 'border-color:var(--accent);box-shadow:var(--shadow-gold);' : ''}">
          <div class="module-card-top">
            <span class="module-num">0${m.module_number}</span>
            <span class="badge">${m.hours} Hrs</span>
          </div>
          <div>
            <h3 class="module-card-title" style="font-size:1.25rem;">${escapeHtml(m.title)}</h3>
            <p style="font-size:0.8rem;color:var(--muted);margin-top:0.35rem;">${m.notes.length} Material${m.notes.length === 1 ? '' : 's'}</p>
          </div>
        </button>
      `;
    })
    .join('');

  bar.querySelectorAll('[data-mod]').forEach((btn) => {
    btn.addEventListener('click', () => {
      selectModule(parseInt(btn.dataset.mod, 10));
    });
  });
  initTiltCards('#modules-tilt-overview .module-tilt-card');
}

function renderModuleSidebar() {
  const side = document.getElementById('module-sidebar-list');
  if (!side) return;
  side.innerHTML = allModules
    .map((m) => `
      <button type="button" class="module-nav-item ${m.module_number === activeModuleNumber ? 'active' : ''}" data-mod="${m.module_number}">
        <div>
          <div style="font-family:var(--font-mono);font-size:0.72rem;color:var(--accent);">MODULE 0${m.module_number}</div>
          <div style="font-weight:600;font-size:0.92rem;color:var(--text);">${escapeHtml(m.title)}</div>
        </div>
        <span class="badge">${m.notes.length}</span>
      </button>
    `)
    .join('');

  side.querySelectorAll('[data-mod]').forEach((btn) => {
    btn.addEventListener('click', () => {
      selectModule(parseInt(btn.dataset.mod, 10));
    });
  });
}

function selectModule(modNum) {
  if (modNum === activeModuleNumber) return;
  const applySwitch = () => {
    activeModuleNumber = modNum;
    const url = new URL(window.location.href);
    url.searchParams.set('module', String(modNum));
    window.history.replaceState({}, '', url);

    const mod = allModules.find((m) => m.module_number === modNum);
    if (mod) {
      recordLocalRecent({
        item_type: 'module',
        item_id: mod.id,
        title: `Module ${mod.module_number}: ${mod.title}`,
        url: `/pages/modules.html?module=${mod.module_number}`,
      });
    }
    renderModuleCardsBar();
    renderModuleSidebar();
    renderActiveModule();
  };

  if (window.playLogoTransition) {
    window.playLogoTransition(applySwitch, 520);
  } else {
    applySwitch();
  }
}

function renderActiveModule() {
  const host = document.getElementById('module-detail-host');
  const mod = allModules.find((m) => m.module_number === activeModuleNumber) || allModules[0];
  if (!host || !mod) return;

  const notesHtml = mod.notes.length
    ? mod.notes
        .map((n) => {
          const isExternal = n.kind === 'link' || n.kind === 'video' || (!n.file_path && n.external_url);
          const viewUrl = isExternal ? n.external_url : `/api/notes/${n.id}/file`;
          const dlUrl = isExternal ? n.external_url : `/api/notes/${n.id}/file?download=true`;
          const canPreview = !isExternal && (n.file_path.endsWith('.pdf') || n.kind === 'pdf' || n.kind === 'ppt' || n.kind === 'image');

          return `
            <article class="glass-card item-card">
              <div>
                <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                  <span class="badge badge-amber">${escapeHtml(n.kind)}</span>
                  <span style="font-size:0.75rem;color:var(--muted);">${n.download_count} downloads ${n.file_size ? `· ${formatBytes(n.file_size)}` : ''}</span>
                </div>
                <h3 style="font-family:var(--font-display);font-size:1.35rem;color:var(--primary);margin-top:0.7rem;">${escapeHtml(n.title)}</h3>
                <p style="font-size:0.88rem;color:var(--muted);margin-top:0.4rem;">${escapeHtml(n.description)}</p>
              </div>
              <div class="item-actions">
                ${
                  canPreview
                    ? `<button type="button" class="btn btn-primary btn-sm view-note-btn" data-id="${n.id}" data-title="${escapeHtml(n.title)}" data-view="${escapeHtml(viewUrl)}" data-dl="${escapeHtml(dlUrl)}" data-mod="${mod.module_number}">View</button>`
                    : `<a href="${escapeHtml(viewUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">Open ${n.kind === 'video' ? 'Video' : 'Link'}</a>`
                }
                ${!isExternal ? `<a href="${escapeHtml(dlUrl)}" class="btn btn-sm" download>Download</a>` : ''}
                <button type="button" class="btn btn-ghost btn-sm bookmark-note-btn" data-id="${n.id}" data-title="${escapeHtml(n.title)}" data-mod="${mod.module_number}">Save</button>
              </div>
            </article>
          `;
        })
        .join('')
    : `<div class="glass-card" style="padding:2rem;grid-column:1/-1;"><p style="color:var(--muted);">No notes uploaded for Module 0${mod.module_number} yet. Notes added by the Admin will appear here automatically.</p></div>`;

  host.innerHTML = `
    <div class="glass-card" style="padding:2rem;margin-bottom:1.75rem;">
      <span class="eyebrow">Module 0${mod.module_number} · ${mod.hours} Teaching Hours</span>
      <h2 class="section-heading" style="font-size:2.3rem;">${escapeHtml(mod.title)}</h2>
      <p style="color:var(--muted);margin-top:0.65rem;max-width:65ch;">${escapeHtml(mod.description)}</p>
    </div>

    <section>
      <h3 style="font-family:var(--font-display);font-size:1.7rem;color:var(--primary);margin-bottom:1rem;">Notes, Slides &amp; Curated Links</h3>
      <div class="items-grid">
        ${notesHtml}
      </div>
    </section>
  `;

  host.querySelectorAll('.view-note-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      openDocumentViewer(btn.dataset.title, btn.dataset.view, btn.dataset.dl, {
        item_type: 'note',
        item_id: parseInt(btn.dataset.id, 10),
        title: btn.dataset.title,
        url: `/pages/modules.html?module=${btn.dataset.mod}&note=${btn.dataset.id}`,
      });
    });
  });

  host.querySelectorAll('.bookmark-note-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      toggleBookmarkItem(
        'note',
        parseInt(btn.dataset.id, 10),
        btn.dataset.title,
        `/pages/modules.html?module=${btn.dataset.mod}&note=${btn.dataset.id}`
      );
    });
  });
}
