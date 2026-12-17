// Tiny wrapper around fetch() so every component doesn't repeat the same
// boilerplate (base URL, JSON headers, Authorization token, error handling).

const BASE_URL = import.meta.env.VITE_API_URL || ''; // '' => use the Vite proxy
const TOKEN_KEY = 'auth_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function handle(res) {
  // 204 No Content (e.g. after DELETE) has no body.
  if (res.status === 204) return null;

  const data = await res.json().catch(() => null);

  if (!res.ok) {
    let message = data?.message || `Request failed (${res.status})`;
    // Validation errors (422) carry per-field messages: show them too.
    if (data?.fieldErrors) {
      message += ': ' + Object.entries(data.fieldErrors)
        .map(([field, msg]) => `${field} - ${msg}`)
        .join('; ');
    }
    const error = new Error(message);
    error.status = res.status;
    error.data = data;
    throw error;
  }

  return data;
}

function authHeaders(auth) {
  const token = getToken();
  return auth && token ? { Authorization: `Bearer ${token}` } : {};
}

/**
 * Make an API call.
 * @param {string} path   e.g. '/api/pets'
 * @param {object} options { method, body, auth }
 * Throws an Error (with .status and .data) on non-2xx responses.
 */
export async function api(path, { method = 'GET', body, auth = true } = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: { 'Content-Type': 'application/json', ...authHeaders(auth) },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  return handle(res);
}

/** Send a multipart form (file uploads). `form` is a FormData. */
export async function apiUpload(path, form, { method = 'POST' } = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: authHeaders(true), // the browser sets the multipart Content-Type itself
    body: form,
  });
  return handle(res);
}

/** Build a query string, skipping empty values: query({ q: 'cat', page: '' }) -> '?q=cat'. */
export function query(params) {
  const entries = Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '' && v !== false);
  return entries.length ? `?${new URLSearchParams(entries)}` : '';
}

/** Full URL of an uploaded file returned by the API (e.g. a pet photo). */
export function fileUrl(path) {
  if (!path) return '';
  return path.startsWith('http') ? path : `${BASE_URL}${path}`;
}

/** WebSocket URL for an API path, with the JWT attached as ?token=. */
export function socketUrl(path) {
  const token = encodeURIComponent(getToken() || '');
  if (BASE_URL) {
    return `${BASE_URL.replace(/\/$/, '').replace(/^http/, 'ws')}${path}?token=${token}`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
  return `${protocol}://${window.location.host}${path}?token=${token}`;
}

/** Download a protected file (e.g. a prescription PDF) and save it. */
export async function downloadFile(path, filename) {
  const res = await fetch(`${BASE_URL}${path}`, { headers: authHeaders(true) });
  if (!res.ok) await handle(res);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
