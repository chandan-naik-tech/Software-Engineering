/**
 * Admin Panel:
 * - Analytics & Download Counts
 * - Modules Editor (editable titles, descriptions, hours)
 * - Notes / PPTs / Links Upload, Reorder & Delete
 * - Question Papers Upload & Delete
 * - Resources & Announcements CMS
 */
let adminModules = [];

document.addEventListener('DOMContentLoaded', async () => {
  renderSharedChrome('admin');

  if (!AuthStore.isAdmin()) {
    document.getElementById('admin-guard').style.display = 'block';
    document.getElementById('admin-workspace').style.display = 'none';
    document.getElementById('admin-login-inline')?.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const data = await apiFetch('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({
            email: document.getElementById('adm-email').value.trim(),
            password: document.getElementById('adm-pass').value,
          }),
        });
        if (data.user.role !== 'admin') {
          showToast('Administrator privileges required.');
          return;
        }
        AuthStore.setSession(data.access_token, data.user);
        window.location.reload();
      } catch (err) {
        showToast(err.message);
      }
    });
    return;
  }

  document.getElementById('admin-guard').style.display = 'none';
  document.getElementById('admin-workspace').style.display = 'block';

  document.querySelectorAll('#admin-tabs .tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const switchTab = () => {
        document.querySelectorAll('#admin-tabs .tab-btn').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        document.querySelectorAll('.admin-pane').forEach((p) => (p.style.display = 'none'));
        document.getElementById(btn.dataset.pane).style.display = 'block';
      };
      if (window.playLogoTransition) window.playLogoTransition(switchTab, 420);
      else switchTab();
    });
  });

  document.getElementById('admin-logout-btn')?.addEventListener('click', () => {
    AuthStore.clear();
    window.location.href = '/';
  });

  await refreshAllAdminData();
  wireAdminForms();
});

async function refreshAllAdminData() {
  adminModules = await apiFetch('/api/modules');
  populateModuleSelects();
  await Promise.all([
    loadAdminAnalytics(),
    renderAdminModulesManager(),
    renderAdminNotesManager(),
    renderAdminPapers(),
    renderAdminResourcesAndAnnouncements(),
    renderAdminSiteContentEditor(),
  ]);
}

function populateModuleSelects() {
  const opts = adminModules
    .map((m) => `<option value="${m.id}">Module ${m.module_number}: ${escapeHtml(m.title)}</option>`)
    .join('');
  ['note-module-id', 'edit-module-select'].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.innerHTML = opts;
  });
}

async function loadAdminAnalytics() {
  try {
    const [stats, analytics] = await Promise.all([
      apiFetch('/api/stats'),
      apiFetch('/api/admin/analytics'),
    ]);

    document.getElementById('adm-stat-downloads').textContent = stats.total_downloads;
    document.getElementById('adm-stat-notes').textContent = stats.notes;
    document.getElementById('adm-stat-papers').textContent = stats.papers;
    document.getElementById('adm-stat-events').textContent = analytics.total_download_events;

    const topHost = document.getElementById('adm-top-downloads');
    const rows = [
      ...analytics.top_notes.map((x) => ({ type: x.kind, title: x.title, count: x.downloads })),
      ...analytics.top_papers.map((x) => ({ type: 'paper', title: x.title, count: x.downloads })),
      ...analytics.top_resources.map((x) => ({ type: x.category, title: x.title, count: x.downloads })),
    ]
      .sort((a, b) => b.count - a.count)
      .slice(0, 10);

    topHost.innerHTML = rows.length
      ? rows
          .map(
            (r) => `
          <tr>
            <td><span class="badge">${escapeHtml(r.type)}</span></td>
            <td>${escapeHtml(r.title)}</td>
            <td style="font-family:var(--font-mono);color:var(--primary);">${r.count}</td>
          </tr>
        `
          )
          .join('')
      : `<tr><td colspan="3" style="color:var(--muted);">No materials uploaded yet.</td></tr>`;
  } catch (err) {
    showToast(err.message);
  }
}

function renderAdminModulesManager() {
  const sel = document.getElementById('edit-module-select');
  const syncForm = () => {
    const mod = adminModules.find((m) => String(m.id) === sel.value) || adminModules[0];
    if (!mod) return;
    document.getElementById('mod-edit-title').value = mod.title;
    document.getElementById('mod-edit-subtitle').value = mod.subtitle;
    document.getElementById('mod-edit-desc').value = mod.description;
    document.getElementById('mod-edit-hours').value = mod.hours;
  };
  sel.onchange = syncForm;
  syncForm();
}

async function renderAdminNotesManager() {
  const notes = await apiFetch('/api/notes');
  const tbody = document.getElementById('adm-notes-table');
  tbody.innerHTML = notes.length
    ? notes
        .map(
          (n) => `
        <tr>
          <td>
            <select class="select move-note-mod" data-id="${n.id}" aria-label="Module for ${escapeHtml(n.title)}" style="min-width:110px;padding:0.35rem 0.5rem;font-size:0.8rem;">
              ${adminModules
                .map((m) => `<option value="${m.id}" ${m.id === n.module_id ? 'selected' : ''}>Mod ${m.module_number}</option>`)
                .join('')}
            </select>
          </td>
          <td>${escapeHtml(n.title)}</td>
          <td><span class="badge badge-amber">${escapeHtml(n.kind)}</span></td>
          <td style="font-family:var(--font-mono);">${n.download_count}</td>
          <td style="display:flex;gap:0.4rem;">
            <button type="button" class="btn btn-ghost btn-sm move-note-btn" data-id="${n.id}" data-order="${Math.max(1, n.sort_order - 1)}">↑</button>
            <button type="button" class="btn btn-danger btn-sm del-note-btn" data-id="${n.id}">Delete</button>
          </td>
        </tr>
      `
        )
        .join('')
    : `<tr><td colspan="5" style="color:var(--muted);">No notes uploaded yet.</td></tr>`;

  tbody.querySelectorAll('.move-note-mod').forEach((sel) => {
    sel.addEventListener('change', async () => {
      await apiFetch(`/api/notes/${sel.dataset.id}`, {
        method: 'PUT',
        body: JSON.stringify({ module_id: parseInt(sel.value, 10) }),
      });
      showToast('Moved note to selected module');
      await refreshAllAdminData();
    });
  });

  tbody.querySelectorAll('.del-note-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await apiFetch(`/api/notes/${btn.dataset.id}`, { method: 'DELETE' });
      showToast('Material deleted');
      await refreshAllAdminData();
    });
  });

  tbody.querySelectorAll('.move-note-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await apiFetch('/api/notes/reorder', {
        method: 'POST',
        body: JSON.stringify({ items: [{ id: parseInt(btn.dataset.id, 10), sort_order: parseInt(btn.dataset.order, 10) }] }),
      });
      showToast('Reordered');
      await refreshAllAdminData();
    });
  });
}

async function renderAdminPapers() {
  const papers = await apiFetch('/api/papers');
  document.getElementById('adm-papers-table').innerHTML = papers.length
    ? papers
        .map(
          (p) => `
        <tr>
          <td>${escapeHtml(p.title)}</td>
          <td>${p.year} · ${escapeHtml(p.session)}</td>
          <td>${escapeHtml(p.scheme)}</td>
          <td style="font-family:var(--font-mono);">${p.download_count}</td>
          <td><button type="button" class="btn btn-danger btn-sm del-paper-btn" data-id="${p.id}">Delete</button></td>
        </tr>
      `
        )
        .join('')
    : `<tr><td colspan="5" style="color:var(--muted);">No question papers uploaded yet.</td></tr>`;

  document.querySelectorAll('.del-paper-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await apiFetch(`/api/papers/${btn.dataset.id}`, { method: 'DELETE' });
      showToast('Question paper deleted');
      await refreshAllAdminData();
    });
  });
}

async function renderAdminResourcesAndAnnouncements() {
  const [resources, anns] = await Promise.all([apiFetch('/api/resources'), apiFetch('/api/announcements')]);

  document.getElementById('adm-resources-table').innerHTML = resources.length
    ? resources
        .map(
          (r) => `
        <tr>
          <td><span class="badge badge-amber">${escapeHtml(r.category)}</span></td>
          <td>${escapeHtml(r.title)}</td>
          <td style="font-family:var(--font-mono);">${r.download_count}</td>
          <td><button type="button" class="btn btn-danger btn-sm del-res-btn" data-id="${r.id}">Delete</button></td>
        </tr>
      `
        )
        .join('')
    : `<tr><td colspan="4" style="color:var(--muted);">No resources added yet.</td></tr>`;

  document.querySelectorAll('.del-res-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await apiFetch(`/api/resources/${btn.dataset.id}`, { method: 'DELETE' });
      showToast('Resource deleted');
      await refreshAllAdminData();
    });
  });

  document.getElementById('adm-anns-table').innerHTML = anns.length
    ? anns
        .map(
          (a) => `
        <tr>
          <td><span class="badge">${escapeHtml(a.tag)}${a.is_pinned ? ' ★' : ''}</span></td>
          <td>${escapeHtml(a.title)}</td>
          <td><button type="button" class="btn btn-danger btn-sm del-ann-btn" data-id="${a.id}">Delete</button></td>
        </tr>
      `
        )
        .join('')
    : `<tr><td colspan="3" style="color:var(--muted);">No announcements posted yet.</td></tr>`;

  document.querySelectorAll('.del-ann-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      await apiFetch(`/api/announcements/${btn.dataset.id}`, { method: 'DELETE' });
      showToast('Announcement removed');
      await refreshAllAdminData();
    });
  });
}

function wireAdminForms() {
  document.getElementById('edit-module-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('edit-module-select').value;
    await apiFetch(`/api/modules/${id}`, {
      method: 'PUT',
      body: JSON.stringify({
        title: document.getElementById('mod-edit-title').value,
        subtitle: document.getElementById('mod-edit-subtitle').value,
        description: document.getElementById('mod-edit-desc').value,
        hours: parseInt(document.getElementById('mod-edit-hours').value || '10', 10),
      }),
    });
    showToast('Module details updated');
    await refreshAllAdminData();
  });

  document.getElementById('upload-note-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch('/api/notes', { method: 'POST', body: fd });
      e.target.reset();
      showToast('Material uploaded and live on Modules page');
      await refreshAllAdminData();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('upload-paper-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch('/api/papers', { method: 'POST', body: fd });
      e.target.reset();
      showToast('Question paper uploaded and live on Papers page');
      await refreshAllAdminData();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('upload-resource-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      await apiFetch('/api/resources', { method: 'POST', body: fd });
      e.target.reset();
      showToast('Course resource published');
      await refreshAllAdminData();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('create-ann-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    await apiFetch('/api/announcements', {
      method: 'POST',
      body: JSON.stringify({
        title: document.getElementById('ann-title').value,
        body: document.getElementById('ann-body').value,
        tag: document.getElementById('ann-tag').value,
        is_pinned: document.getElementById('ann-pinned').checked,
      }),
    });
    e.target.reset();
    showToast('Announcement posted');
    await refreshAllAdminData();
  });

  document.getElementById('site-content-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const values = {};
    document.querySelectorAll('#site-content-fields [data-cms-input]').forEach((el) => {
      values[el.dataset.cmsInput] = el.value;
    });
    try {
      await apiFetch('/api/site-content', {
        method: 'PUT',
        body: JSON.stringify({ values }),
      });
      showToast('All website text & faculty details saved!');
      if (window.applySiteContent) window.applySiteContent();
    } catch (err) {
      showToast(err.message);
    }
  });
}

const SITE_CONTENT_GROUPS = [
  {
    group: 'Subject Faculty & Institution',
    fields: [
      ['faculty_name', 'Faculty Name'],
      ['faculty_initials', 'Faculty Avatar Initials'],
      ['faculty_eyebrow', 'Faculty Section Eyebrow'],
      ['faculty_department', 'Department & College'],
      ['faculty_college', 'Institution Name'],
      ['faculty_quote', 'Faculty Message / Quote', 'textarea'],
      ['faculty_hours', 'Consultation Hours'],
      ['faculty_room', 'Office / Block / College'],
    ],
  },
  {
    group: 'Hero, 3D Book & Stats',
    fields: [
      ['hero_kicker', 'University Kicker'],
      ['hero_title_line1', 'Hero Title Line 1'],
      ['hero_title_line2', 'Hero Title Line 2'],
      ['hero_meta_code', 'Hero Subject Code'],
      ['hero_meta_scheme', 'Hero Scheme Line'],
      ['hero_tagline', 'Hero Tagline', 'textarea'],
      ['hero_cta_modules', 'Primary Button 1'],
      ['hero_cta_papers', 'Primary Button 2'],
      ['hero_cta_resources', 'Primary Button 3'],
      ['hero_book_badge', '3D Book Badge'],
      ['hero_book_title', '3D Book Cover Title'],
      ['hero_book_sub', '3D Book Subtitle'],
      ['hero_stage_caption', '3D Stage Caption'],
      ['stat_label_modules', 'Stat 1 Label'],
      ['stat_label_notes', 'Stat 2 Label'],
      ['stat_label_papers', 'Stat 3 Label'],
      ['stat_value_scheme', 'Stat 4 Value (Scheme)'],
      ['stat_label_scheme', 'Stat 4 Label'],
    ],
  },
  {
    group: 'About Course & Outcomes',
    fields: [
      ['about_eyebrow', 'About Eyebrow'],
      ['about_heading', 'About Heading'],
      ['about_lead', 'About Description', 'textarea'],
      ['co1_title', 'Outcome 1 Title'],
      ['co1_text', 'Outcome 1 Description'],
      ['co2_title', 'Outcome 2 Title'],
      ['co2_text', 'Outcome 2 Description'],
      ['co3_title', 'Outcome 3 Title'],
      ['co3_text', 'Outcome 3 Description'],
      ['co5_title', 'Outcome 4 Title'],
      ['co5_text', 'Outcome 4 Description'],
      ['compendium_badge', 'Compendium Book Badge'],
      ['compendium_title', 'Compendium Book Title'],
      ['compendium_sub', 'Compendium Book Subtitle'],
    ],
  },
  {
    group: 'Navigation, Page Headings & Footer',
    fields: [
      ['nav_code', 'Navbar Code'],
      ['nav_brand', 'Navbar Subject Name'],
      ['home_modules_eyebrow', 'Home Modules Eyebrow'],
      ['home_modules_heading', 'Home Modules Heading'],
      ['modules_page_eyebrow', 'Modules Page Eyebrow'],
      ['modules_page_heading', 'Modules Page Heading'],
      ['modules_page_lead', 'Modules Page Description', 'textarea'],
      ['papers_page_eyebrow', 'Papers Page Eyebrow'],
      ['papers_page_heading', 'Papers Page Heading'],
      ['papers_page_lead', 'Papers Page Description', 'textarea'],
      ['resources_page_eyebrow', 'Resources Page Eyebrow'],
      ['resources_page_heading', 'Resources Page Heading'],
      ['resources_page_lead', 'Resources Page Description', 'textarea'],
      ['announcements_eyebrow', 'Announcements Eyebrow'],
      ['announcements_heading', 'Announcements Heading'],
      ['footer_title', 'Footer Title'],
      ['footer_subtitle', 'Footer Subtitle'],
    ],
  },
];

async function renderAdminSiteContentEditor() {
  const host = document.getElementById('site-content-fields');
  if (!host) return;
  try {
    const content = await apiFetch('/api/site-content');
    host.innerHTML = SITE_CONTENT_GROUPS.map(
      (grp) => `
      <div class="glass-card" style="padding:1.25rem;display:flex;flex-direction:column;gap:0.85rem;">
        <h4 style="font-family:var(--font-display);font-size:1.35rem;color:var(--primary);border-bottom:1px solid var(--divider);padding-bottom:0.5rem;">${escapeHtml(grp.group)}</h4>
        ${grp.fields
          .map(([key, label, kind]) => {
            const val = escapeHtml(content[key] ?? '');
            return `
              <div class="field-group">
                <label class="field-label" for="cms-${key}">${escapeHtml(label)}</label>
                ${
                  kind === 'textarea'
                    ? `<textarea id="cms-${key}" data-cms-input="${key}" class="textarea" rows="2">${val}</textarea>`
                    : `<input id="cms-${key}" data-cms-input="${key}" class="input" value="${val}"/>`
                }
              </div>
            `;
          })
          .join('')}
      </div>
    `
    ).join('');
  } catch (err) {
    host.innerHTML = `<p style="color:var(--danger);">Could not load site content: ${escapeHtml(err.message)}</p>`;
  }
}
