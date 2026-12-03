// Lokal lagring. All data stannar på enheten.

const KEY = 'cft-coach:v1';

const DEFAULT = {
  version: 1,
  checkins: [], // { id, date, ts, system, word, exerciseId, feedback, questionId, answer }
  settings: {
    weeklyGoal: 5,
    aiEnabled: false,
    geminiKey: '',
    geminiModel: 'gemini-flash-lite-latest',
    aiShareText: false,
  },
  plan: null, // { source: 'ai', updated, checkinCount, weights, favor, focus, note }
  ai: {},     // { lastAttempt, lastSuccess, lastError }
};

export function load() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return structuredClone(DEFAULT);
    const data = JSON.parse(raw);
    // v0.2.2: byt gamla standardmodellen mot lite-varianten.
    if (data.settings?.geminiModel === 'gemini-flash-latest') data.settings.geminiModel = 'gemini-flash-lite-latest';
    return { ...structuredClone(DEFAULT), ...data, settings: { ...DEFAULT.settings, ...data.settings } };
  } catch {
    return structuredClone(DEFAULT);
  }
}

export function save(state) {
  try {
    localStorage.setItem(KEY, JSON.stringify(state));
    return true;
  } catch {
    return false;
  }
}

// API-nyckeln följer aldrig med i exporten.
export function exportJson(state) {
  return JSON.stringify({ ...state, settings: { ...state.settings, geminiKey: '' } }, null, 2);
}

export function importJson(text) {
  const data = JSON.parse(text);
  if (!data || !Array.isArray(data.checkins)) throw new Error('Ogiltig fil');
  return { ...structuredClone(DEFAULT), ...data, settings: { ...DEFAULT.settings, ...data.settings } };
}

export function reset() {
  try { localStorage.removeItem(KEY); } catch {}
  return structuredClone(DEFAULT);
}

// --- Datumhjälp (lokal tid) ---

export function dateKey(d = new Date()) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

export function parseKey(key) {
  const [y, m, d] = key.split('-').map(Number);
  return new Date(y, m - 1, d);
}

export function daysBetween(aKey, bKey) {
  return Math.round((parseKey(bKey) - parseKey(aKey)) / 86400000);
}

// Måndag som veckostart.
export function weekDays(today = new Date()) {
  const d = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  const offset = (d.getDay() + 6) % 7;
  d.setDate(d.getDate() - offset);
  return Array.from({ length: 7 }, (_, i) => {
    const x = new Date(d);
    x.setDate(d.getDate() + i);
    return dateKey(x);
  });
}
