/**
 * Student & Faculty Authentication + Student Dashboard (Bookmarks, Recently Viewed, Progress)
 */
document.addEventListener('DOMContentLoaded', () => {
  renderSharedChrome('auth');
  renderAuthView();
});

async function renderAuthView() {
  const user = AuthStore.getUser();
  const guestPanel = document.getElementById('auth-guest-panel');
  const dashPanel = document.getElementById('auth-dashboard-panel');

  if (!user || !AuthStore.getToken()) {
    guestPanel.style.display = 'grid';
    dashPanel.style.display = 'none';
    wireAuthForms();
    return;
  }

  guestPanel.style.display = 'none';
  dashPanel.style.display = 'block';

  document.getElementById('dash-user-name').textContent = user.name;
  document.getElementById('dash-user-meta').textContent = `${user.email}${user.usn ? ` · ${user.usn}` : ''} · Role: ${user.role.toUpperCase()}`;

  const adminBtn = document.getElementById('dash-admin-link');
  if (adminBtn) adminBtn.style.display = user.role === 'admin' ? 'inline-flex' : 'none';

  document.getElementById('logout-btn')?.addEventListener('click', () => {
    AuthStore.clear();
    showToast('Signed out successfully.');
    renderAuthView();
    renderSharedChrome('auth');
  });

  await Promise.all([loadDashboardProgress(), loadDashboardBookmarks(), loadDashboardRecent()]);
}

function wireAuthForms() {
  document.getElementById('login-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const email = document.getElementById('login-email').value.trim();
    const password = document.getElementById('login-password').value;
    try {
      const data = await apiFetch('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      AuthStore.setSession(data.access_token, data.user);
      showToast(`Welcome back, ${data.user.name}!`);
      if (data.user.role === 'admin') {
        window.location.href = '/pages/admin.html';
        return;
      }
      renderSharedChrome('auth');
      renderAuthView();
    } catch (err) {
      showToast(err.message);
    }
  });

  document.getElementById('register-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const name = document.getElementById('reg-name').value.trim();
    const usn = document.getElementById('reg-usn').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;
    try {
      const data = await apiFetch('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({ name, usn, email, password }),
      });
      AuthStore.setSession(data.access_token, data.user);
      showToast('Student account created!');
      renderSharedChrome('auth');
      renderAuthView();
    } catch (err) {
      showToast(err.message);
    }
  });
}

async function loadDashboardProgress() {
  const host = document.getElementById('dash-progress-list');
  try {
    const data = await apiFetch('/api/progress');
    host.innerHTML = data.modules
      .map(
        (m) => `
      <a href="/pages/modules.html?module=${m.module_number}" class="topic-item" style="text-decoration:none;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong style="color:var(--primary);">Module 0${m.module_number}: ${escapeHtml(m.title)}</strong>
          <span class="badge badge-amber">${m.completed}/${m.total} (${m.percent}%)</span>
        </div>
      </a>
    `
      )
      .join('');
  } catch {
    host.innerHTML = `<p style="color:var(--muted);">Unable to load progress.</p>`;
  }
}

async function loadDashboardBookmarks() {
  const host = document.getElementById('dash-bookmarks-list');
  try {
    const items = await apiFetch('/api/bookmarks');
    if (!items.length) {
      host.innerHTML = `<p style="color:var(--muted);">No bookmarks yet. Click "Save" on any note, paper, or resource.</p>`;
      return;
    }
    host.innerHTML = items
      .map(
        (b) => `
      <a href="${escapeHtml(b.url)}" class="topic-item" style="text-decoration:none;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong style="color:var(--primary);">${escapeHtml(b.title)}</strong>
          <span class="badge">${escapeHtml(b.item_type)}</span>
        </div>
      </a>
    `
      )
      .join('');
  } catch {
    host.innerHTML = `<p style="color:var(--muted);">Unable to load bookmarks.</p>`;
  }
}

async function loadDashboardRecent() {
  const host = document.getElementById('dash-recent-list');
  try {
    const items = await apiFetch('/api/recent');
    if (!items.length) {
      host.innerHTML = `<p style="color:var(--muted);">No recently viewed materials yet.</p>`;
      return;
    }
    host.innerHTML = items
      .map(
        (r) => `
      <a href="${escapeHtml(r.url)}" class="topic-item" style="text-decoration:none;">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <strong style="color:var(--primary);">${escapeHtml(r.title)}</strong>
          <span class="badge badge-amber">${escapeHtml(r.item_type)}</span>
        </div>
      </a>
    `
      )
      .join('');
  } catch {
    host.innerHTML = `<p style="color:var(--muted);">Unable to load recent views.</p>`;
  }
}
