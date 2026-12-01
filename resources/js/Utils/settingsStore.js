// settingsStore.js — Gerenciamento centralizado de preferências da aplicação

const STORAGE_KEY = 'insightutil_settings';
const EVENT_NAME = 'insightutil-settings-changed';

export const DEFAULT_SETTINGS = Object.freeze({
  autoUpdate: true,
  darkTheme: true,
  notifications: true,
  refreshInterval: 4000,
  cpuThreshold: 80,
  memoryThreshold: 85,
  apiUrl: ''
});

function normalizeSettings(raw = {}) {
  const merged = { ...DEFAULT_SETTINGS, ...(raw || {}) };
  return {
    autoUpdate: Boolean(merged.autoUpdate),
    darkTheme: merged.darkTheme === undefined ? true : Boolean(merged.darkTheme),
    notifications: merged.notifications === undefined ? true : Boolean(merged.notifications),
    refreshInterval: Math.max(1000, Number(merged.refreshInterval) || DEFAULT_SETTINGS.refreshInterval),
    cpuThreshold: Math.min(100, Math.max(1, Number(merged.cpuThreshold) || DEFAULT_SETTINGS.cpuThreshold)),
    memoryThreshold: Math.min(100, Math.max(1, Number(merged.memoryThreshold) || DEFAULT_SETTINGS.memoryThreshold)),
    apiUrl: typeof merged.apiUrl === 'string' ? merged.apiUrl.trim() : ''
  };
}

export function getSettings() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      return normalizeSettings(JSON.parse(saved));
    }
  } catch (_) {
    // ignore corrupted storage
  }
  return normalizeSettings();
}

export function applyTheme(darkTheme) {
  if (typeof document !== 'undefined' && document.documentElement) {
    document.documentElement.setAttribute('data-theme', darkTheme ? 'dark' : 'light');
  }
}

export function saveSettings(nextSettings) {
  const normalized = normalizeSettings(nextSettings);
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
  } catch (_) {}
  applyTheme(normalized.darkTheme);
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent(EVENT_NAME, { detail: normalized }));
  }
  return normalized;
}

export function resetSettings() {
  return saveSettings(DEFAULT_SETTINGS);
}

export function onSettingsChanged(callback) {
  const handler = (event) => {
    callback(event?.detail || getSettings());
  };
  if (typeof window !== 'undefined') {
    window.addEventListener(EVENT_NAME, handler);
  }
  return () => {
    if (typeof window !== 'undefined') {
      window.removeEventListener(EVENT_NAME, handler);
    }
  };
}

export default {
  DEFAULT_SETTINGS,
  getSettings,
  saveSettings,
  resetSettings,
  applyTheme,
  onSettingsChanged
};
