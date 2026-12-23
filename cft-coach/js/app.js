import { EXERCISES, SYSTEMS, FEELING_WORDS, BREATH_PATTERNS } from './library.js';
import * as store from './store.js';
import { chooseExercise, chooseQuestion } from './planner.js';
import * as ai from './ai.js';
import { bro, companionHtml, medKompis, aterstallKompis, NOTTER_PER_CHECKIN } from './companion.js';
import { plantSvg, plantDays, milestoneFor, nextMilestone } from './plant.js';

const APP_VERSION = '0.3.2';
let state = store.load();
const app = document.getElementById('app');

// Pågående check-in (sparas först när den är klar).
let draft = null;
let timer = null;
let view = 'home';

// Uppdatering från bakgrundsjobb (AI-plan).
function setState(fn) {
  state = fn(state);
  persist();
  if (view === 'home') updateFocusCard();
  if (view === 'settings') updateAiStatus();
}

function refreshInBackground(opts) {
  if (bro) return; // Korren har ingen internetåtkomst
  ai.maybeRefresh(() => state, setState, opts);
}

// ---------- Hjälpfunktioner ----------

const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const exerciseById = (id) => EXERCISES.find((e) => e.id === id);

function persist() {
  if (!store.save(state)) {
    toast('Kunde inte spara på enheten. Kontrollera att webbplatsdata är tillåten.');
  }
}

function toast(msg) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = msg;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function clearTimer() {
  if (timer) { clearInterval(timer); clearTimeout(timer); timer = null; }
}

const CRISIS_PATTERNS = [
  /självmord/i, /ta livet av/i, /ta mitt liv/i, /döda mig/i,
  /vill (jag )?(bara )?dö/i, /(vill|orkar) (jag )?(inte|inte längre) leva/i, /inte (vill|orkar) leva/i,
  /skada mig själv/i, /skära mig/i, /ingen mening (med )?att leva/i, /livet är meningslöst/i,
  /försvinna för alltid/i, /slippa vakna/i,
];
const needsSupport = (text) => CRISIS_PATTERNS.some((re) => re.test(text || ''));

const SUPPORT_HTML = `
  <div class="support">
    <h3>Du förtjänar stöd</h3>
    <p>Det låter som att det är tungt just nu. Den här appen räcker inte för det – prata med en människa.</p>
    <ul>
      <li><strong>Akut fara:</strong> ring <a href="tel:112">112</a></li>
      <li><strong>Mind Självmordslinjen:</strong> ring <a href="tel:90101">90101</a> eller chatta på mind.se (dygnet runt)</li>
      <li><strong>Sjukvårdsrådgivning:</strong> ring <a href="tel:1177">1177</a></li>
    </ul>
  </div>`;

const DONE_LINES = [
  'Bra att du tog dig den här stunden.',
  'Det räcker. Du har gjort något snällt för dig själv idag.',
  'Små stunder, ofta. Det är så det växer.',
  'Tack för att du stannade upp en stund.',
  'Vänlighet mot dig själv är en färdighet – och du har tränat den idag.',
];

// ---------- Veckorytm ----------

function weekStatus() {
  const days = store.weekDays();
  const done = new Set(state.checkins.map((c) => c.date));
  const today = store.dateKey();
  return {
    days: days.map((d) => ({ date: d, done: done.has(d), today: d === today, future: d > today })),
    count: days.filter((d) => done.has(d)).length,
    goal: state.settings.weeklyGoal,
  };
}

function weekHtml() {
  const w = weekStatus();
  const names = ['M', 'T', 'O', 'T', 'F', 'L', 'S'];
  const dots = w.days
    .map((d, i) => `<div class="day ${d.done ? 'done' : ''} ${d.today ? 'today' : ''} ${d.future ? 'future' : ''}">
        <span class="dot"></span><span class="dname">${names[i]}</span></div>`)
    .join('');
  const msg = w.count >= w.goal
    ? 'Veckans rytm är nådd. Resten är bonus – eller vila.'
    : `${w.count} av ${w.goal} dagar den här veckan. Vilodagar räknas inte emot dig.`;
  return `<div class="week">${dots}</div><p class="muted center">${msg}</p>`;
}

function greeting() {
  const today = store.dateKey();
  if (state.checkins.length === 0) return 'Välkommen. En check-in tar ett par minuter.';
  const lastDate = state.checkins.reduce((m, c) => (c.date < today && c.date > m ? c.date : m), '');
  if (lastDate && store.daysBetween(lastDate, today) >= 3 && !state.checkins.some((c) => c.date === today)) {
    return 'Välkommen tillbaka. Lägg märke till hur du pratar med dig själv om uppehållet – och prova en vänligare ton.';
  }
  const h = new Date().getHours();
  if (h < 10) return 'God morgon.';
  if (h < 17) return 'Hej igen.';
  return 'God kväll.';
}

// ---------- Vyer ----------

function plantCaption(days) {
  if (days === 0) return 'Ett frö. Det gror vid din första check-in.';
  const next = nextMilestone(days);
  const base = `${days} ${days === 1 ? 'dag' : 'dagar'} med check-in`;
  return next ? `${base} · något nytt vid ${next}` : base;
}

function plantCardHtml({ grow = false, days = plantDays(state.checkins), nya = 0 } = {}) {
  if (bro) return companionHtml(esc, { nya });
  return `<div class="plant-card">${plantSvg(days, { grow })}<p class="muted small center">${esc(plantCaption(days))}</p></div>`;
}

function focusCardHtml() {
  const p = state.plan;
  if (!p || !p.focus) return '';
  return `<div class="focus"><span class="label">Fokus just nu</span><strong>${esc(p.focus)}</strong>${p.note ? `<span class="muted small">${esc(p.note)}</span>` : ''}</div>`;
}

function updateFocusCard() {
  const el = document.getElementById('focus-slot');
  if (el) el.innerHTML = focusCardHtml();
}

function renderHome() {
  clearTimer();
  view = 'home';
  draft = null;
  const doneToday = state.checkins.some((c) => c.date === store.dateKey());
  app.innerHTML = `
    <section class="screen">
      ${bro
        ? `<div class="namnrad"><h1>${esc(bro.namn())}</h1><button data-act="rename">Byt namn</button></div>`
        : '<h1>Medkänsla, dagligen</h1>'}
      <p class="lead">${esc(greeting())}</p>
      ${plantCardHtml()}
      ${weekHtml()}
      ${bro && !bro.pauserRedo() ? '<button class="secondary" data-act="apps">Välj appar som ska få en paus</button>' : ''}
      <div id="focus-slot">${focusCardHtml()}</div>
      ${doneToday
        ? `<p class="center ok">Du har checkat in idag ✓</p>
           <button class="secondary" data-act="start">Gör en till</button>`
        : `<button class="primary" data-act="start">Starta check-in <span class="sub">ca 2 min</span></button>`}
      <button class="secondary" data-act="breathe">Bara andas en stund</button>
      <nav class="links">
        <a href="#" data-act="history">Historik</a>
        <a href="#" data-act="settings">Inställningar</a>
        <a href="#" data-act="support">Behöver du stöd nu?</a>
      </nav>
      ${bro ? '' : `<p class="muted small center version">v${APP_VERSION}</p>`}
    </section>`;
  refreshInBackground();
}

function renderSystem() {
  view = 'checkin';
  draft = { id: crypto.randomUUID(), date: store.dateKey(), ts: Date.now(), excluded: [] };
  app.innerHTML = `
    <section class="screen">
      ${stepper(1)}
      <h2>Var är du mest just nu?</h2>
      <p class="muted">De tre känslosystemen. Det finns inget rätt svar.</p>
      <div class="systems">
        ${Object.entries(SYSTEMS).map(([k, s]) => `
          <button class="system sys-${k}" data-act="system" data-val="${k}">
            <strong>${s.label}</strong><span>${s.hint}</span>
          </button>`).join('')}
      </div>
      <a href="#" class="back" data-act="home">Avbryt</a>
    </section>`;
}

function renderWord() {
  const words = FEELING_WORDS[draft.system];
  app.innerHTML = `
    <section class="screen">
      ${stepper(1)}
      <h2>Ett ord för det? <span class="muted small">(valfritt)</span></h2>
      <div class="chips">
        ${words.map((w) => `<button class="chip" data-act="word" data-val="${esc(w)}">${esc(w)}</button>`).join('')}
      </div>
      <button class="secondary" data-act="word" data-val="">Hoppa över</button>
    </section>`;
}

function pickExercise() {
  const { exercise, why } = chooseExercise(state, draft.system, draft.excluded);
  draft.exerciseId = exercise.id;
  draft.why = why;
}

function renderExerciseIntro() {
  clearTimer();
  const ex = exerciseById(draft.exerciseId);
  const total = ex.type === 'breath' ? ex.duration : ex.steps.reduce((a, s) => a + s[1], 0);
  app.innerHTML = `
    <section class="screen">
      ${stepper(2)}
      <h2>${esc(ex.title)}</h2>
      <p class="muted small">${esc(draft.why)}</p>
      ${ex.intro ? `<p>${esc(ex.intro)}</p>` : ''}
      <p class="muted">Ungefär ${Math.round(total / 15) * 15 || 15} sekunder.</p>
      <button class="primary" data-act="begin">Börja</button>
      <a href="#" class="back" data-act="swap">Byt övning</a>
    </section>`;
}

function renderExerciseRun() {
  const ex = exerciseById(draft.exerciseId);
  if (ex.type === 'breath') return runBreath(ex);
  return runGuided(ex);
}

// Visuell andningsguide: en cirkel som växer på inandning och krymper på utandning,
// en yttre ring som visar hur stor den blir, och sekunder kvar i fasen.
function mountBreath(root, {
  inhale, exhale, holdIn = 0, holdOut = 0, duration,
  inLabel = 'Andas in', outLabel = 'Andas ut', holdInLabel = 'Håll', holdOutLabel = 'Vila', onEnd,
}) {
  root.innerHTML = `
    <div class="breath-wrap" id="bwrap">
      <div class="breath-ring"></div>
      <div class="breath" id="circle"></div>
      <div class="breath-center"><div class="breath-label" id="blabel"></div><div class="breath-count" id="bcount"></div></div>
    </div>
    <div class="progress"><div class="bar" id="bar"></div></div>
    <p class="muted small center" id="bleft"></p>`;
  const wrap = root.querySelector('#bwrap');
  const circle = root.querySelector('#circle');
  const label = root.querySelector('#blabel');
  const count = root.querySelector('#bcount');
  const bar = root.querySelector('#bar');
  const left = root.querySelector('#bleft');

  // Faser i en cykel: in → (håll) → ut → (vila)
  const phases = [
    { key: 'in', dur: inhale, label: inLabel, expand: true },
    { key: 'holdIn', dur: holdIn, label: holdInLabel, expand: true, hold: true },
    { key: 'out', dur: exhale, label: outLabel, expand: false },
    { key: 'holdOut', dur: holdOut, label: holdOutLabel, expand: false, hold: true },
  ].filter((p) => p.dur > 0);
  const cycle = phases.reduce((a, p) => a + p.dur, 0);
  // Avsluta efter hel cykel så att övningen inte bryts mitt i ett andetag.
  const total = Math.max(cycle, Math.round(duration / cycle) * cycle);
  const start = performance.now();
  let current = null;
  circle.getBoundingClientRect(); // tvinga layout så att första inandningen animeras

  const tick = () => {
    const t = (performance.now() - start) / 1000;
    if (t >= total) {
      clearTimer();
      wrap.classList.remove('holding');
      circle.style.transitionDuration = '1.5s';
      circle.classList.remove('expand');
      label.textContent = 'Klart';
      count.textContent = '';
      bar.style.width = '100%';
      left.textContent = '';
      onEnd?.();
      return;
    }
    let pos = t % cycle;
    let phase = phases[0];
    for (const p of phases) {
      if (pos < p.dur) { phase = p; break; }
      pos -= p.dur;
    }
    if (phase !== current) {
      current = phase;
      if (!phase.hold) circle.style.transitionDuration = `${phase.dur}s`;
      circle.classList.toggle('expand', phase.expand);
      wrap.classList.toggle('holding', !!phase.hold);
      label.textContent = phase.label;
    }
    // Går hela vägen till 0 inom fasens tid: 4 och 0 visas en halv sekund var, siffrorna emellan en hel
    count.textContent = Math.max(0, Math.round(phase.dur - pos));
    bar.style.width = `${(t / total) * 100}%`;
    const rem = Math.ceil(total - t);
    left.textContent = rem >= 60 ? `${Math.floor(rem / 60)}:${String(rem % 60).padStart(2, '0')} kvar` : `${rem} s kvar`;
  };
  tick();
  timer = setInterval(tick, 50);
}

const patternText = (p) =>
  [`${p.inhale} in`, p.holdIn && `${p.holdIn} håll`, `${p.exhale} ut`, p.holdOut && `${p.holdOut} vila`].filter(Boolean).join(' · ');

function runBreath(ex) {
  app.innerHTML = `
    <section class="screen">
      ${stepper(2)}
      <h2>${esc(ex.title)}</h2>
      <div id="breath-root"></div>
      <button class="secondary" data-act="exdone" id="exbtn">Hoppa vidare</button>
    </section>`;
  const btn = document.getElementById('exbtn');
  mountBreath(document.getElementById('breath-root'), {
    ...ex,
    onEnd: () => { btn.textContent = 'Klar'; btn.className = 'primary'; },
  });
}

// Fristående andning från startsidan.
function renderBreatheSetup() {
  clearTimer();
  view = 'breathe';
  const sel = { pattern: BREATH_PATTERNS[0].id, minutes: 2 };
  const draw = () => {
    app.innerHTML = `
      <section class="screen">
        <h2>Bara andas</h2>
        <p class="muted">Räknas inte som check-in. Bara en stund för dig.</p>
        <div class="options">
          ${BREATH_PATTERNS.map((p) => `<button class="option ${p.id === sel.pattern ? 'sel' : ''}" data-pattern="${p.id}">
            <strong>${esc(p.title)}</strong><span>${patternText(p)} – ${esc(p.hint)}</span></button>`).join('')}
        </div>
        <div class="chips">
          ${[1, 2, 3, 5].map((m) => `<button class="chip ${m === sel.minutes ? 'sel' : ''}" data-min="${m}">${m} min</button>`).join('')}
        </div>
        <button class="primary" id="go">Börja</button>
        <a href="#" class="back" data-act="home">Tillbaka</a>
      </section>`;
    app.querySelectorAll('[data-pattern]').forEach((b) => (b.onclick = () => { sel.pattern = b.dataset.pattern; draw(); }));
    app.querySelectorAll('[data-min]').forEach((b) => (b.onclick = () => { sel.minutes = Number(b.dataset.min); draw(); }));
    document.getElementById('go').onclick = () => runFreeBreath(sel);
  };
  draw();
}

function runFreeBreath(sel) {
  const p = BREATH_PATTERNS.find((x) => x.id === sel.pattern);
  app.innerHTML = `
    <section class="screen">
      <h2>${esc(p.title)} andning</h2>
      <div id="breath-root"></div>
      <button class="secondary" data-act="home" id="endbtn">Avsluta</button>
    </section>`;
  const btn = document.getElementById('endbtn');
  mountBreath(document.getElementById('breath-root'), {
    inhale: p.inhale, exhale: p.exhale, holdIn: p.holdIn, holdOut: p.holdOut, duration: sel.minutes * 60,
    onEnd: () => { btn.textContent = 'Klar'; btn.className = 'primary'; },
  });
}

function runGuided(ex) {
  let i = 0;
  const show = () => {
    clearTimer();
    const [text, secs] = ex.steps[i];
    const last = i === ex.steps.length - 1;
    app.innerHTML = `
      <section class="screen">
        ${stepper(2)}
        <h2>${esc(ex.title)}</h2>
        <p class="muted small">Steg ${i + 1} av ${ex.steps.length}</p>
        <p class="step-text">${esc(text)}</p>
        <div class="progress"><div class="bar" id="bar"></div></div>
        <button class="${last ? 'secondary' : 'secondary'}" id="next">${last ? 'Klar' : 'Nästa'}</button>
      </section>`;
    const bar = document.getElementById('bar');
    const next = document.getElementById('next');
    const start = Date.now();
    timer = setInterval(() => {
      const t = (Date.now() - start) / 1000;
      bar.style.width = `${Math.min(100, (t / secs) * 100)}%`;
      if (t >= secs) {
        clearTimer();
        next.className = 'primary';
      }
    }, 200);
    next.onclick = () => {
      if (last) return renderFeedback();
      i += 1;
      show();
    };
  };
  show();
}

function renderFeedback() {
  clearTimer();
  app.innerHTML = `
    <section class="screen">
      ${stepper(2)}
      <h2>Hur var det?</h2>
      <p class="muted">Hjälper appen att lära sig vad som fungerar för dig.</p>
      <div class="feedback">
        <button data-act="feedback" data-val="yes">Hjälpte</button>
        <button data-act="feedback" data-val="meh">Sådär</button>
        <button data-act="feedback" data-val="no">Inte idag</button>
      </div>
    </section>`;
}

function renderReflect() {
  const ex = exerciseById(draft.exerciseId);
  const q = chooseQuestion(state, ex.category);
  draft.questionId = q.id;
  draft.questionText = q.text;
  app.innerHTML = `
    <section class="screen">
      ${stepper(3)}
      <h2>${esc(q.text)}</h2>
      <textarea id="answer" rows="4" placeholder="Några ord räcker. Eller bara tänk på det."></textarea>
      <button class="primary" data-act="reflect">Spara</button>
      <button class="secondary" data-act="reflect-skip">Jag tänkte på det</button>
    </section>`;
}

function finishCheckin(answer) {
  const entry = {
    id: draft.id,
    date: draft.date,
    ts: draft.ts,
    system: draft.system,
    word: draft.word || '',
    exerciseId: draft.exerciseId,
    feedback: draft.feedback || null,
    questionId: draft.questionId,
    question: draft.questionText,
    answer: answer || '',
  };
  const daysBefore = plantDays(state.checkins);
  state.checkins.push(entry);
  persist();
  const daysAfter = plantDays(state.checkins);
  bro?.nyaNotter(NOTTER_PER_CHECKIN);
  renderDone(needsSupport(entry.answer) || needsSupport(entry.word), daysAfter > daysBefore ? daysAfter : null);
  refreshInBackground();
}

function renderDone(showSupport, newDay) {
  const line = DONE_LINES[state.checkins.length % DONE_LINES.length];
  const milestone = newDay && !bro ? milestoneFor(newDay) : null;
  app.innerHTML = `
    <section class="screen">
      <h1 class="center">Klart</h1>
      <p class="lead center">${esc(line)}</p>
      ${showSupport ? SUPPORT_HTML : ''}
      ${plantCardHtml({ grow: !!newDay, nya: NOTTER_PER_CHECKIN })}
      ${milestone ? `<p class="center milestone">${esc(milestone)}</p>` : ''}
      ${weekHtml()}
      <button class="primary" data-act="home">Till start</button>
    </section>`;
  draft = null;
}

function renderHistory() {
  view = 'history';
  const items = [...state.checkins].reverse();
  const fb = { yes: 'Hjälpte', meh: 'Sådär', no: 'Inte idag' };
  app.innerHTML = `
    <section class="screen">
      <h2>Historik</h2>
      ${items.length === 0 ? '<p class="muted">Inga check-ins än.</p>' : ''}
      <ul class="history">
        ${items.map((c) => {
          const ex = exerciseById(c.exerciseId);
          return `<li>
            <div class="hrow"><strong>${esc(c.date)}</strong>
              <span class="tag sys-${esc(c.system)}">${esc(SYSTEMS[c.system]?.label)}${c.word ? ' · ' + esc(c.word) : ''}</span></div>
            <div class="muted small">${esc(ex?.title || c.exerciseId)}${c.feedback ? ' · ' + fb[c.feedback] : ''}</div>
            ${c.answer ? `<div class="answer"><em>${esc(c.question)}</em><br>${esc(c.answer)}</div>` : ''}
          </li>`;
        }).join('')}
      </ul>
      <a href="#" class="back" data-act="home">Tillbaka</a>
    </section>`;
}

function aiStatusText() {
  const a = state.ai || {};
  if (ai.isRunning()) return 'Uppdaterar plan i bakgrunden…';
  if (a.lastError) return `Senaste försöket misslyckades: ${a.lastError}`;
  if (state.plan?.updated) return `Plan uppdaterad ${new Date(state.plan.updated).toLocaleString('sv-SE', { dateStyle: 'short', timeStyle: 'short' })}${state.plan.model ? ` (${state.plan.model})` : ''}.`;
  if (state.checkins.length < 3) return 'Planen skapas efter tre check-ins.';
  return 'Ingen plan än – skapas nästa gång du öppnar appen.';
}

function updateAiStatus() {
  const el = document.getElementById('ai-status');
  if (el) el.textContent = aiStatusText();
}

function renderSettings() {
  view = 'settings';
  const st = state.settings;
  app.innerHTML = `
    <section class="screen">
      <h2>Inställningar</h2>
      ${bro ? `<button class="primary" data-act="apps">Appar och tider</button>
      <p class="muted small">Välj vilka appar som får en paus och hur länge var och en får vara öppen.</p>` : ''}
      <label class="field">Veckorytm (dagar per vecka)
        <select id="goal">
          ${[2, 3, 4, 5, 6, 7].map((n) => `<option ${n === state.settings.weeklyGoal ? 'selected' : ''}>${n}</option>`).join('')}
        </select>
      </label>
      ${bro ? '' : `<h3>AI-anpassning</h3>
      <p class="muted small">När appen öppnas skickas ibland en sammanfattning av dina senaste check-ins (läge, ord, övning, feedback) till Gemini, som föreslår vad du ska fokusera på. Det sker i bakgrunden och appen fungerar likadant utan.</p>
      <label class="field">Aktivera <input type="checkbox" id="aiEnabled" ${st.aiEnabled ? 'checked' : ''}></label>
      <label class="stack">Gemini API-nyckel
        <input type="password" id="geminiKey" value="${esc(st.geminiKey)}" placeholder="Hämtas på aistudio.google.com" autocomplete="off">
      </label>
      <label class="stack">Modell
        <input type="text" id="geminiModel" value="${esc(st.geminiModel)}" autocomplete="off">
      </label>
      <label class="field">Skicka med reflektionstexter <input type="checkbox" id="aiShareText" ${st.aiShareText ? 'checked' : ''}></label>
      <p class="muted small">Nyckeln sparas bara på den här enheten och följer inte med i exporten.</p>
      <p class="small" id="ai-status">${esc(aiStatusText())}</p>
      <button class="secondary" id="aiNow">Uppdatera plan nu</button>
      ${state.plan ? '<button class="secondary" id="aiClear">Rensa AI-plan</button>' : ''}`}
      <h3>Din data</h3>
      <p class="muted small">Allt sparas bara på den här enheten. Exportera ibland som säkerhetskopia.</p>
      <button class="secondary" data-act="export">Exportera (JSON)</button>
      <label class="secondary filebtn">Importera<input type="file" id="importfile" accept="application/json" hidden></label>
      <button class="danger" data-act="reset">Radera all data</button>
      <h3>Om appen</h3>
      <p class="muted small">Övningarna bygger på idéer från compassion focused therapy (CFT). Appen är ett stöd för daglig träning, inte en ersättning för behandling.</p>
      ${bro ? '' : `<p class="muted small">Växten: i CFT liknas arbetet med sinnet ibland vid trädgårdsskötsel – man väljer vad man vill odla och tar hand om det, utan att skuldbelägga sig för ogräset. Växten växer med antalet dagar du checkat in och vissnar aldrig.</p>`}
      <a href="#" class="back" data-act="home">Tillbaka</a>
    </section>`;
  document.getElementById('goal').onchange = (e) => {
    state.settings.weeklyGoal = Number(e.target.value);
    persist();
  };
  const bindSetting = (id, key, prop = 'value', after) => {
    document.getElementById(id).onchange = (e) => {
      state.settings[key] = prop === 'checked' ? e.target.checked : e.target.value.trim();
      persist();
      after?.();
    };
  };
  if (!bro) {
  bindSetting('aiEnabled', 'aiEnabled', 'checked');
  bindSetting('geminiKey', 'geminiKey');
  bindSetting('geminiModel', 'geminiModel');
  bindSetting('aiShareText', 'aiShareText', 'checked');
  document.getElementById('aiNow').onclick = () => {
    if (!ai.aiReady(state)) return toast('Aktivera AI och fyll i en API-nyckel först.');
    if (state.checkins.length === 0) return toast('Gör minst en check-in först.');
    refreshInBackground({ force: true });
    updateAiStatus();
  };
  const clearBtn = document.getElementById('aiClear');
  if (clearBtn) clearBtn.onclick = () => { state.plan = null; persist(); renderSettings(); };
  }
  document.getElementById('importfile').onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      const key = state.settings.geminiKey;
      state = store.importJson(await file.text());
      if (bro) aterstallKompis(state);
      state.settings.geminiKey = state.settings.geminiKey || key;
      persist();
      toast('Data importerad.');
      renderHome();
    } catch {
      toast('Kunde inte läsa filen.');
    }
  };
}

function renderSupport() {
  view = 'support';
  app.innerHTML = `<section class="screen">${SUPPORT_HTML}<a href="#" class="back" data-act="home">Tillbaka</a></section>`;
}

function stepper(n) {
  return `<div class="stepper">${[1, 2, 3].map((i) => `<span class="${i <= n ? 'on' : ''}"></span>`).join('')}</div>`;
}

// ---------- Händelser ----------

app.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act]');
  if (!el) return;
  e.preventDefault();
  const val = el.dataset.val;
  switch (el.dataset.act) {
    case 'home': return renderHome();
    case 'start': return renderSystem();
    case 'system': draft.system = val; return renderWord();
    case 'word':
      draft.word = val;
      pickExercise();
      return renderExerciseIntro();
    case 'swap':
      draft.excluded.push(draft.exerciseId);
      pickExercise();
      return renderExerciseIntro();
    case 'begin': return renderExerciseRun();
    case 'exdone': clearTimer(); return renderFeedback();
    case 'feedback': draft.feedback = val; return renderReflect();
    case 'reflect': return finishCheckin(document.getElementById('answer').value.trim());
    case 'reflect-skip': return finishCheckin('');
    case 'history': return renderHistory();
    case 'settings': return renderSettings();
    case 'support': return renderSupport();
    case 'breathe': return renderBreatheSetup();
    case 'apps': return bro.appval();
    case 'rename': return bro.bytNamn();
    case 'export': {
      if (bro) return bro.exportera(`cft-coach-${store.dateKey()}.json`, medKompis(store.exportJson(state)));
      const blob = new Blob([store.exportJson(state)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `cft-coach-${store.dateKey()}.json`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      return;
    }
    case 'reset':
      if (confirm('Radera alla check-ins och inställningar på den här enheten?')) {
        state = store.reset();
        renderHome();
      }
      return;
  }
});

renderHome();

// Androids bakåtknapp och återkomst från appvalet
window.tillbaka = () => { if (view === 'home') return false; renderHome(); return true; };
window.uppdatera = () => { if (view === 'home') renderHome(); };

if (!bro && 'serviceWorker' in navigator) {
  navigator.serviceWorker.register('./sw.js').catch(() => {});
}
