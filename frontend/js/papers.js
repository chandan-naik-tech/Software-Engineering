/**
 * Previous Year Question Papers Page (Filters, In-Browser View, Download, Bookmark)
 */
document.addEventListener('DOMContentLoaded', () => {
  renderSharedChrome('papers');

  ['filter-year', 'filter-session', 'filter-scheme'].forEach((id) => {
    document.getElementById(id)?.addEventListener('change', loadPapers);
  });

  loadPapers();
});

async function loadPapers() {
  const host = document.getElementById('papers-grid');
  if (!host) return;
  const year = document.getElementById('filter-year')?.value || '';
  const session = document.getElementById('filter-session')?.value || '';
  const scheme = document.getElementById('filter-scheme')?.value || '';

  const qs = new URLSearchParams();
  if (year) qs.set('year', year);
  if (session) qs.set('session', session);
  if (scheme) qs.set('scheme', scheme);

  try {
    const papers = await apiFetch(`/api/papers${qs.toString() ? `?${qs.toString()}` : ''}`);
    if (!papers.length) {
      host.innerHTML = `<div class="glass-card" style="padding:2rem;grid-column:1/-1;"><p style="color:var(--muted);">No question papers available yet. Papers uploaded by the Admin will appear here.</p></div>`;
      return;
    }

    host.innerHTML = papers
      .map(
        (p) => `
      <article class="glass-card item-card">
        <div>
          <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">
            <span class="badge badge-amber">${escapeHtml(p.scheme)}</span>
            <span style="font-family:var(--font-mono);font-size:0.78rem;color:var(--muted);">${escapeHtml(p.session)} · ${p.year}</span>
          </div>
          <h3 style="font-family:var(--font-display);font-size:1.38rem;color:var(--primary);margin-top:0.75rem;">${escapeHtml(p.title)}</h3>
          <p style="font-size:0.82rem;color:var(--muted);margin-top:0.4rem;">Code: ${escapeHtml(p.subject_code)} · ${p.download_count} downloads ${p.file_size ? `· ${formatBytes(p.file_size)}` : ''}</p>
        </div>
        <div class="item-actions">
          <button type="button" class="btn btn-primary btn-sm view-paper-btn" data-id="${p.id}" data-path="${escapeHtml(p.file_path)}" data-title="${escapeHtml(p.title)}">View Paper</button>
          <a href="/api/papers/${p.id}/file?download=true" class="btn btn-sm" download>Download</a>
          <button type="button" class="btn btn-ghost btn-sm bookmark-paper-btn" data-id="${p.id}" data-title="${escapeHtml(p.title)}">Save</button>
        </div>
      </article>
    `
      )
      .join('');

    host.querySelectorAll('.view-paper-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.dataset.id, 10);
        openDocumentViewer(btn.dataset.title, `/api/papers/${id}/file`, `/api/papers/${id}/file?download=true`, {
          item_type: 'paper',
          item_id: id,
          filePath: btn.dataset.path,
          title: btn.dataset.title,
          url: `/pages/papers.html?paper=${id}`,
        });
      });
    });

    host.querySelectorAll('.bookmark-paper-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const id = parseInt(btn.dataset.id, 10);
        toggleBookmarkItem('paper', id, btn.dataset.title, `/pages/papers.html?paper=${id}`);
      });
    });
  } catch (err) {
    host.innerHTML = `<p style="color:var(--danger);">Failed to load question papers: ${escapeHtml(err.message)}</p>`;
  }
}
