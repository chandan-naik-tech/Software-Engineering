/**
 * API Client & Local Storage Helpers for VTU BCS501 Portal
 * Open access for students (bookmarks, progress, recent views stored locally).
 * Authentication is strictly for Admin uploads/edits/deletions.
 */
const API_BASE = '';

const AuthStore = {
  getToken() {
    return localStorage.getItem('bcs501_token') || '';
  },
  getUser() {
    try {
      const raw = localStorage.getItem('bcs501_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },
  setSession(token, user) {
    localStorage.setItem('bcs501_token', token);
    localStorage.setItem('bcs501_user', JSON.stringify(user));
  },
  clear() {
    localStorage.removeItem('bcs501_token');
    localStorage.removeItem('bcs501_user');
  },
  isAdmin() {
    const u = this.getUser();
    return Boolean(u && u.role === 'admin' && this.getToken());
  },
};

const BookmarkStore = {
  getAll() {
    try {
      return JSON.parse(localStorage.getItem('bcs501_bookmarks') || '[]');
    } catch {
      return [];
    }
  },
  has(itemType, itemId) {
    return this.getAll().some((b) => b.item_type === itemType && b.item_id === itemId);
  },
  toggle(itemType, itemId, title, url) {
    const items = this.getAll();
    const idx = items.findIndex((b) => b.item_type === itemType && b.item_id === itemId);
    if (idx >= 0) {
      items.splice(idx, 1);
      localStorage.setItem('bcs501_bookmarks', JSON.stringify(items));
      return false;
    }
    items.unshift({
      item_type: itemType,
      item_id: itemId,
      title,
      url,
      created_at: new Date().toISOString(),
    });
    localStorage.setItem('bcs501_bookmarks', JSON.stringify(items));
    return true;
  },
};

async function apiFetch(path, options = {}) {
  const headers = new Headers(options.headers || {});
  const token = AuthStore.getToken();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const resp = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (resp.status === 204) return null;

  const text = await resp.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!resp.ok) {
    if (resp.status === 413) {
      throw new Error('File is too large for serverless upload (max ~4 MB on Vercel). For larger PDFs, upload to Google Drive/OneDrive and paste the External URL.');
    }
    const message = (data && (data.detail || data.message)) || `Request failed (${resp.status})`;
    throw new Error(typeof message === 'string' ? message : JSON.stringify(message));
  }
  return data;
}

function recordLocalRecent(item) {
  try {
    const existing = JSON.parse(localStorage.getItem('bcs501_recent') || '[]');
    const filtered = existing.filter((x) => !(x.item_type === item.item_type && x.item_id === item.item_id));
    filtered.unshift({ ...item, viewed_at: new Date().toISOString() });
    localStorage.setItem('bcs501_recent', JSON.stringify(filtered.slice(0, 10)));
  } catch {
    // ignore storage errors
  }
}

function getLocalRecent() {
  try {
    return JSON.parse(localStorage.getItem('bcs501_recent') || '[]');
  } catch {
    return [];
  }
}

function escapeHtml(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatBytes(bytes) {
  if (!bytes) return '';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1048576) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1048576).toFixed(2)} MB`;
}

window.AuthStore = AuthStore;
window.BookmarkStore = BookmarkStore;
window.apiFetch = apiFetch;
window.recordLocalRecent = recordLocalRecent;
window.getLocalRecent = getLocalRecent;
window.escapeHtml = escapeHtml;
window.formatBytes = formatBytes;
