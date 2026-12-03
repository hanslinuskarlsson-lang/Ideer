// Väljer dagens övning och fråga utifrån dagsläge, senaste veckan och vad som hjälpt förut.
// Regelbaserat i v0.1. I v0.2 kan en AI-genererad plan (state.plan.weights) läggas ovanpå.

import { EXERCISES, QUESTIONS, CATEGORIES } from './library.js';
import { dateKey, daysBetween } from './store.js';

const BASE = {
  hot: { soothe: 3, self: 2, critic: 1.5, body: 1.5, drive: 0.5 },
  driv: { soothe: 2, drive: 3, body: 1.5, self: 1, critic: 1 },
  lugn: { self: 2.5, drive: 2, soothe: 1, body: 1, critic: 1 },
};

const FEEDBACK_VALUE = { yes: 1, meh: 0, no: -1 };

export function recentCheckins(state, days = 7, today = dateKey()) {
  return state.checkins.filter((c) => {
    const diff = daysBetween(c.date, today);
    return diff >= 0 && diff < days;
  });
}

export function categoryWeights(state, system) {
  const w = { ...BASE[system] };
  const reasons = [];
  const recent = recentCheckins(state, 7);

  const hotCount = recent.filter((c) => c.system === 'hot').length;
  const calmCount = recent.filter((c) => c.system === 'lugn').length;

  if (hotCount >= 3) {
    w.critic += 1;
    reasons.push('mycket hotsystem senaste veckan');
  }
  if (recent.length >= 3 && calmCount === 0) {
    w.soothe += 1;
    reasons.push('lite lugn senaste veckan');
  }

  // v0.2: AI-plan justerar vikterna.
  const plan = state.plan;
  if (plan && plan.weights) {
    for (const [cat, mult] of Object.entries(plan.weights)) {
      if (w[cat] != null && typeof mult === 'number') w[cat] *= mult;
    }
    if (plan.focus) reasons.push(`fokus just nu: ${plan.focus.toLowerCase()}`);
  }

  return { weights: w, reasons };
}

export function exerciseScores(state) {
  const sums = {};
  for (const c of state.checkins) {
    if (!c.exerciseId || !(c.feedback in FEEDBACK_VALUE)) continue;
    const s = (sums[c.exerciseId] ||= { total: 0, n: 0 });
    s.total += FEEDBACK_VALUE[c.feedback];
    s.n += 1;
  }
  const out = {};
  for (const [id, s] of Object.entries(sums)) out[id] = s.total / s.n;
  return out;
}

function weightedPick(items, rand = Math.random) {
  const total = items.reduce((a, it) => a + it.weight, 0);
  let r = rand() * total;
  for (const it of items) {
    r -= it.weight;
    if (r <= 0) return it;
  }
  return items[items.length - 1];
}

export function chooseExercise(state, system, exclude = []) {
  const { weights, reasons } = categoryWeights(state, system);
  const scores = exerciseScores(state);
  const lastIds = state.checkins.slice(-3).map((c) => c.exerciseId);
  const avoid = new Set([...lastIds, ...exclude]);

  let pool = EXERCISES.filter((e) => !avoid.has(e.id));
  if (pool.length === 0) pool = EXERCISES.filter((e) => !exclude.includes(e.id));
  if (pool.length === 0) pool = EXERCISES;

  const favored = new Set(state.plan?.favor || []);
  const items = pool.map((e) => {
    const score = scores[e.id] ?? 0;
    const boost = favored.has(e.id) ? 1.5 : 1;
    return { exercise: e, weight: Math.max(0.05, weights[e.category] * (1 + 0.5 * score) * boost) };
  });

  const picked = weightedPick(items).exercise;
  const why = [`du är mest i ${labelFor(system)} idag`, ...reasons];
  if ((scores[picked.id] ?? 0) > 0.3) why.push('den har hjälpt dig förut');

  return { exercise: picked, why: `${CATEGORIES[picked.category]} – vald för att ${why.join(', ')}.` };
}

export function chooseQuestion(state, category) {
  const recentQ = new Set(state.checkins.slice(-4).map((c) => c.questionId));
  let pool = QUESTIONS.filter((q) => q.for.includes(category) && !recentQ.has(q.id));
  if (pool.length === 0) pool = QUESTIONS.filter((q) => !recentQ.has(q.id));
  if (pool.length === 0) pool = QUESTIONS;
  return pool[Math.floor(Math.random() * pool.length)];
}

function labelFor(system) {
  return { hot: 'hotsystemet', driv: 'drivsystemet', lugn: 'lugnsystemet' }[system];
}
