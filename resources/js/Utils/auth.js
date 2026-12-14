let accessToken = null;
let refreshPromise = null;
let sessionChecked = false;

function getBaseApiUrl() {
  try {
    const settings = localStorage.getItem('insightutil_settings');
    if (settings) {
      const parsed = JSON.parse(settings);
      if (parsed.apiUrl) {
        return parsed.apiUrl.replace(/\/$/, '');
      }
    }
  } catch (_) {}
  return '';
}

function decodeJwtPayload(token) {
  if (!token) return null;
  try {
    const parts = token.split('.');
    if (parts.length !== 3) return null;
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=');
    const binary = atob(padded);
    const bytes = Uint8Array.from(binary, (c) => c.charCodeAt(0));
    const json = new TextDecoder('utf-8').decode(bytes);
    return JSON.parse(json);
  } catch (_) {
    return null;
  }
}

export async function login(email, senha) {
  const baseUrl = getBaseApiUrl();
  const resp = await fetch(`${baseUrl}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify({ email, senha }),
  });

  if (!resp.ok) {
    let detail = 'Email ou senha inválidos';
    try {
      const err = await resp.json();
      if (err.detail) detail = err.detail;
    } catch (_) {}
    throw new Error(detail);
  }

  const data = await resp.json();
  accessToken = data.access_token;
  sessionChecked = true;
  try {
    sessionStorage.removeItem('insightutil_new_enrollment_key');
  } catch (_) {}
  return data;
}

export async function signupInstancia(payload) {
  const baseUrl = getBaseApiUrl();
  const resp = await fetch(`${baseUrl}/auth/signup-instancia`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(payload),
  });

  if (!resp.ok) {
    let detail = 'Não foi possível concluir o cadastro';
    try {
      const err = await resp.json();
      if (Array.isArray(err.detail) && err.detail[0]?.msg) {
        detail = err.detail[0].msg;
      } else if (err.detail) {
        detail = err.detail;
      }
    } catch (_) {}
    throw new Error(detail);
  }

  const data = await resp.json();
  accessToken = data.access_token;
  sessionChecked = true;
  if (data.enrollment_key) {
    try {
      sessionStorage.setItem('insightutil_new_enrollment_key', data.enrollment_key);
    } catch (_) {}
  }
  return data;
}

export async function logoutAll() {
  const baseUrl = getBaseApiUrl();
  const currentToken = accessToken;
  accessToken = null;
  sessionChecked = true;
  try {
    sessionStorage.removeItem('insightutil_new_enrollment_key');
  } catch (_) {}
  if (currentToken) {
    try {
      await fetch(`${baseUrl}/auth/logout-all`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${currentToken}` },
        credentials: 'include',
      });
    } catch (_) {}
  }
}

export async function logout() {
  const baseUrl = getBaseApiUrl();
  const currentToken = accessToken;
  accessToken = null;
  sessionChecked = true;
  try {
    sessionStorage.removeItem('insightutil_new_enrollment_key');
  } catch (_) {}

  if (currentToken) {
    try {
      await fetch(`${baseUrl}/auth/logout`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${currentToken}` },
        credentials: 'include',
      });
    } catch (_) {}
  }
}

export function getAccessToken() {
  return accessToken;
}

export function isAuthenticated() {
  return Boolean(accessToken);
}

/**
 * Tenta restaurar/renovar o access_token em memória usando o cookie HttpOnly
 * `refresh_token`. Deduplica chamadas concorrentes para evitar colisões na
 * rotação do refresh token (ex.: ao recarregar a página com F5).
 */
export async function restoreSession({ force = false } = {}) {
  if (accessToken && !force) {
    return true;
  }
  if (!force && sessionChecked && !accessToken) {
    return false;
  }
  if (refreshPromise) {
    return await refreshPromise;
  }

  const baseUrl = getBaseApiUrl();
  refreshPromise = (async () => {
    try {
      const resp = await fetch(`${baseUrl}/auth/refresh`, {
        method: 'POST',
        credentials: 'include',
      });
      if (resp.ok) {
        const data = await resp.json();
        accessToken = data.access_token || null;
        sessionChecked = true;
        return Boolean(accessToken);
      }
      accessToken = null;
      sessionChecked = true;
      return false;
    } catch (_) {
      return false;
    } finally {
      refreshPromise = null;
    }
  })();

  return await refreshPromise;
}

export function getUserPapel() {
  const payload = decodeJwtPayload(accessToken);
  return payload?.papel || null;
}

export function getUserNome() {
  const payload = decodeJwtPayload(accessToken);
  return payload?.nome || null;
}

export async function apiFetch(url, options = {}) {
  const headers = {
    ...(options.headers || {}),
  };

  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`;
  }

  let resp = await fetch(url, {
    ...options,
    headers,
    credentials: 'include',
  });

  if (resp.status === 401) {
    const refreshed = await restoreSession({ force: true });
    if (refreshed && accessToken) {
      const retryHeaders = {
        ...(options.headers || {}),
        Authorization: `Bearer ${accessToken}`,
      };
      return await fetch(url, {
        ...options,
        headers: retryHeaders,
        credentials: 'include',
      });
    }

    await logout();
    if (window.location.pathname !== '/login') {
      window.location.href = '/login';
    }
  }

  return resp;
}

export default {
  login,
  signupInstancia,
  logout,
  logoutAll,
  restoreSession,
  getAccessToken,
  isAuthenticated,
  getUserPapel,
  getUserNome,
  apiFetch,
};

