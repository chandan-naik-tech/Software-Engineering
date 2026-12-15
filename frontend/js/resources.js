/**
 * Resources Page: Official Syllabus PDF, Textbooks, Reference Books & Important Links
 */
let activeCategory = '';

document.addEventListener('DOMContentLoaded', () => {
  renderSharedChrome('resources');
  const params = new URLSearchParams(window.location.search);
  activeCategory = params.get('category') || '';

  document.querySelectorAll('#resource-tabs .tab-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.cat === activeCategory);
    btn.addEventListener('click', () => {
      const nextCat = btn.dataset.cat;
      const runSwitch = () => {
        activeCategory = nextCat;
        document.querySelectorAll('#resource-tabs .tab-btn').forEach((b) => b.classList.toggle('active', b === btn));
        loadResources();
      };
      if (window.playLogoTransition) window.playLogoTransition(runSwitch, 480);
      else runSwitch();
    });
  });

  loadResources();
});

async function loadResources() {
  const host = document.getElementById('resources-grid');
  if (!host) return;
  try {
    const url = activeCategory ? `/api/resources?category=${encodeURIComponent(activeCategory)}` : '/api/resources';
    const items = await apiFetch(url);
    if (!items.length) {
      host.innerHTML = `<div class="glass-card" style="padding:2rem;grid-column:1/-1;"><p style="color:var(--muted);">No resources added yet. Resources published by the Admin will appear here.</p></div>`;
      return;
    }

    host.innerHTML = items
      .map((r) => {
        const isLink = !r.file_path && r.external_url;
        const viewUrl = isLink ? r.external_url : `/api/resources/${r.id}/file`;
        const dlUrl = isLink ? r.external_url : `/api/resources/${r.id}/file?download=true`;
        return `
          <article class="glass-card item-card">
            <div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                <span class="badge badge-amber">${escapeHtml(r.category)}</span>
                <span style="font-size:0.75rem;color:var(--muted);">${r.download_count} downloads</span>
              </div>
              <h3 style="font-family:var(--font-display);font-size:1.38rem;color:var(--primary);margin-top:0.7rem;">${escapeHtml(r.title)}</h3>
              ${r.author_or_source ? `<p style="font-size:0.8rem;color:var(--accent);margin-top:0.25rem;">${escapeHtml(r.author_or_source)}</p>` : ''}
              <p style="font-size:0.88rem;color:var(--muted);margin-top:0.5rem;">${escapeHtml(r.description)}</p>
            </div>
            <div class="item-actions">
              ${
                isLink
                  ? `<a href="${escapeHtml(viewUrl)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">Open External Link</a>`
                  : `<button type="button" class="btn btn-primary btn-sm view-res-btn" data-id="${r.id}" data-path="${escapeHtml(r.file_path)}" data-title="${escapeHtml(r.title)}">View</button>
                     <a href="${escapeHtml(dlUrl)}" class="btn btn-sm" download>Download</a>`
              }
              <button type="button" class="btn btn-ghost btn-sm bookmark-res-btn" data-id="${r.id}" data-title="${escapeHtml(r.title)}">Save</button>
            </div>
          </article>
        `;
      })
      .join('');

    host.querySelectorAll('.view-res-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.dataset.id, 10);
        openDocumentViewer(btn.dataset.title, `/api/resources/${id}/file`, `/api/resources/${id}/file?download=true`, {
          item_type: 'resource',
          item_id: id,
          filePath: btn.dataset.path,
          title: btn.dataset.title,
          url: `/pages/resources.html`,
        });
      });
    });

    host.querySelectorAll('.bookmark-res-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.dataset.id, 10);
        toggleBookmarkItem('resource', id, btn.dataset.title, `/pages/resources.html`);
      });
    });
  } catch (err) {
    host.innerHTML = `<p style="color:var(--danger);">Failed to load resources: ${escapeHtml(err.message)}</p>`;
  }
}
