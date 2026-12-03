// v0.2: AI-anpassning som körs i bakgrunden när appen används (ingen schemaläggning).
// Skickar en anonymiserad sammanfattning till Gemini och får tillbaka vikter/fokus
// som planeraren lägger ovanpå regelmotorn. Fel ignoreras tyst – regler är alltid fallback.

import { EXERCISES, CATEGORIES } from './library.js';
import { dateKey, daysBetween } from './store.js';

const MIN_NEW_CHECKINS = 3;   // minst så här många nya check-ins sedan förra planen
const MAX_PLAN_AGE_DAYS = 3;  // ... eller planen är så här gammal (och minst 1 ny check-in)
const RETRY_HOURS = 6;        // vänta efter misslyckat försök
const HISTORY_DAYS = 14;

let running = false;

export function aiReady(state) {
  const s = state.settings;
  return Boolean(s.aiEnabled && s.geminiKey);
}

export function shouldRefresh(state, now = Date.now()) {
  if (!aiReady(state) || running) return false;
  if (typeof navigator !== 'undefined' && navigator.onLine === false) return false;
  const ai = state.ai || {};
  if (ai.lastAttempt && now - ai.lastAttempt < RETRY_HOURS * 3600e3 && ai.lastError) return false;

  const total = state.checkins.length;
  if (total < MIN_NEW_CHECKINS) return false;
  const plan = state.plan;
  if (!plan) return true;
  const fresh = total - (plan.checkinCount || 0);
  const ageDays = (now - plan.updated) / 86400e3;
  return fresh >= MIN_NEW_CHECKINS || (fresh >= 1 && ageDays >= MAX_PLAN_AGE_DAYS);
}

export function buildSummary(state) {
  const today = dateKey();
  const recent = state.checkins.filter((c) => daysBetween(c.date, today) < HISTORY_DAYS);
  const byId = Object.fromEntries(EXERCISES.map((e) => [e.id, e]));
  return {
    period_days: HISTORY_DAYS,
    weekly_goal: state.settings.weeklyGoal,
    checkins: recent.map((c) => ({
      days_ago: daysBetween(c.date, today),
      system: c.system,
      word: c.word || undefined,
      exercise: c.exerciseId,
      category: byId[c.exerciseId]?.category,
      feedback: c.feedback || undefined,
      ...(state.settings.aiShareText && c.answer ? { question: c.question, reflection: c.answer.slice(0, 300) } : {}),
    })),
  };
}

const SYSTEM_PROMPT = `Du är rådgivare åt en app för daglig träning i compassion focused therapy (CFT).
Användaren gör korta check-ins: väljer vilket känslosystem som dominerar (hot, driv, lugn),
gör en 1–2 minuters övning ur ett fast bibliotek, betygsätter den (yes/meh/no) och svarar ibland på en reflektionsfråga.

Din uppgift: utifrån sammanfattningen, bestäm vad appen bör fokusera på de närmaste dagarna.
- weights: multiplikator per kategori (0.5–2.0). 1.0 = oförändrat.
- favor: upp till 5 övnings-id ur biblioteket som passar extra bra nu (ta hänsyn till feedback).
- focus: kort fokus på svenska, max 8 ord, varm men saklig ton, inget lull lull (t.ex. "Mjuka upp den inre kritikern").
- note: en mening på svenska (max 20 ord) om varför, riktad till användaren med "du".
Ställ inga diagnoser. Om något tyder på kris, sätt focus till "Sök stöd hos en människa" och vikta soothe högt.`;

const SCHEMA = {
  type: 'OBJECT',
  properties: {
    weights: {
      type: 'OBJECT',
      properties: Object.fromEntries(Object.keys(CATEGORIES).map((k) => [k, { type: 'NUMBER' }])),
      required: Object.keys(CATEGORIES),
    },
    favor: { type: 'ARRAY', items: { type: 'STRING' } },
    focus: { type: 'STRING' },
    note: { type: 'STRING' },
  },
  required: ['weights', 'favor', 'focus', 'note'],
};

function libraryText() {
  return EXERCISES.map((e) => `${e.id} (${e.category}): ${e.title}`).join('\n');
}

export const DEFAULT_MODEL = 'gemini-flash-lite-latest';
// Provas i tur och ordning om en modell är överbelastad (503/429) eller inte finns (404).
const FALLBACK_MODELS = ['gemini-flash-lite-latest', 'gemini-2.5-flash-lite', 'gemini-flash-latest'];
const RETRYABLE = new Set([404, 429, 500, 503]);

export async function requestPlan(state, fetchImpl = fetch) {
  const first = (state.settings.geminiModel || DEFAULT_MODEL).trim();
  const models = [...new Set([first, ...FALLBACK_MODELS])];
  let lastErr;
  for (const model of models) {
    try {
      const plan = await requestPlanWith(state, model, fetchImpl);
      plan.model = model;
      return plan;
    } catch (err) {
      lastErr = err;
      if (!RETRYABLE.has(err.status)) throw err;
    }
  }
  throw lastErr;
}

async function requestPlanWith(state, model, fetchImpl) {
  const { geminiKey } = state.settings;
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`;
  const body = {
    systemInstruction: { parts: [{ text: SYSTEM_PROMPT }] },
    contents: [{
      role: 'user',
      parts: [{ text: `Kategorier: ${JSON.stringify(CATEGORIES)}\n\nÖvningsbibliotek:\n${libraryText()}\n\nSammanfattning:\n${JSON.stringify(buildSummary(state))}` }],
    }],
    generationConfig: { responseMimeType: 'application/json', responseSchema: SCHEMA, temperature: 0.4 },
  };
  const res = await fetchImpl(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'x-goog-api-key': geminiKey },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let msg = `${model}: HTTP ${res.status}`;
    try { msg += ' ' + ((await res.json()).error?.message || ''); } catch {}
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  const data = await res.json();
  const text = data.candidates?.[0]?.content?.parts?.map((p) => p.text || '').join('') || '';
  return sanitizePlan(JSON.parse(text), state);
}

export function sanitizePlan(raw, state) {
  const ids = new Set(EXERCISES.map((e) => e.id));
  const weights = {};
  for (const k of Object.keys(CATEGORIES)) {
    const v = Number(raw?.weights?.[k]);
    weights[k] = Number.isFinite(v) ? Math.min(2, Math.max(0.5, v)) : 1;
  }
  const clip = (s, n) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  return {
    source: 'ai',
    updated: Date.now(),
    checkinCount: state.checkins.length,
    weights,
    favor: Array.isArray(raw?.favor) ? raw.favor.filter((id) => ids.has(id)).slice(0, 5) : [],
    focus: clip(raw?.focus, 80),
    note: clip(raw?.note, 200),
  };
}

// Körs i bakgrunden. onDone(state) anropas när en ny plan sparats.
export async function maybeRefresh(getState, setState, { force = false } = {}) {
  const state = getState();
  if (running || !aiReady(state)) return;
  if (!force && !shouldRefresh(state)) return;
  running = true;
  const ai = { ...(state.ai || {}), lastAttempt: Date.now() };
  let update;
  try {
    const plan = await requestPlan(state);
    update = (s) => ({ ...s, plan, ai: { ...ai, lastError: null, lastSuccess: Date.now() } });
  } catch (err) {
    update = (s) => ({ ...s, ai: { ...ai, lastError: String(err.message || err).slice(0, 200) } });
  }
  running = false;
  setState(update);
}

export const isRunning = () => running;
