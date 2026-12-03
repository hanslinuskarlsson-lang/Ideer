import { EXERCISES, SYSTEMS, FEELING_WORDS } from './library.js';
import * as store from './store.js';
import { chooseExercise, chooseQuestion } from './planner.js';

let state = store.load();
const app = document.getElementById('app');

// Pågående check-in (sparas först när den är klar).
let draft = null;
let timer = null;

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
  const prior = state.checkins.filter((c) => c.date < today);
  if (state.checkins.length === 0) return 'Välkommen. En check-in tar ett par minuter.';
  const last = prior[prior.length - 1];
  if (last && store.daysBetween(last.date, today) >= 3 && !state.checkins.some((c) => c.date === today)) {
    return 'Välkommen tillbaka. Lägg märke till hur du pratar med dig själv om uppehållet – och prova en vänligare ton.';
  }
  const h = new Date().getHours();
  if (h < 10) return 'God morgon.';
  if (h < 17) return 'Hej igen.';
  return 'God kväll.';
}

// ---------- Vyer ----------

function renderHome() {
  clearTimer();
  draft = null;
  const doneToday = state.checkins.some((c) => c.date === store.dateKey());
  app.innerHTML = `
    <section class="screen">
      <h1>Medkänsla, dagligen</h1>
      <p class="lead">${esc(greeting())}</p>
      ${weekHtml()}
      ${doneToday
        ? `<p class="center ok">Du har checkat in idag ✓</p>
           <button class="secondary" data-act="start">Gör en till</button>`
        : `<button class="primary" data-act="start">Starta check-in <span class="sub">ca 2 min</span></button>`}
      <nav class="links">
        <a href="#" data-act="history">Historik</a>
        <a href="#" data-act="settings">Inställningar</a>
        <a href="#" data-act="support">Behöver du stöd nu?</a>
      </nav>
    </section>`;
}

function renderSystem() {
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

function runBreath(ex) {
  app.innerHTML = `
    <section class="screen">
      ${stepper(2)}
      <h2>${esc(ex.title)}</h2>
      <div class="breath-wrap"><div class="breath" id="circle"></div><div class="breath-label" id="blabel">Andas in</div></div>
      <div class="progress"><div class="bar" id="bar"></div></div>
      <button class="secondary" data-act="exdone" id="exbtn">Hoppa vidare</button>
    </section>`;
  const circle = document.getElementById('circle');
  const label = document.getElementById('blabel');
  const bar = document.getElementById('bar');
  const btn = document.getElementById('exbtn');
  const start = Date.now();
  let phase = null;

  const tick = () => {
    const t = (Date.now() - start) / 1000;
    const cycle = ex.inhale + ex.exhale;
    const inCycle = t % cycle;
    const p = inCycle < ex.inhale ? 'in' : 'out';
    if (p !== phase) {
      phase = p;
      const dur = p === 'in' ? ex.inhale : ex.exhale;
      circle.style.transitionDuration = `${dur}s`;
      circle.classList.toggle('expand', p === 'in');
      label.textContent = p === 'in' ? 'Andas in' : 'Andas ut';
    }
    bar.style.width = `${Math.min(100, (t / ex.duration) * 100)}%`;
    if (t >= ex.duration) {
      clearTimer();
      label.textContent = 'Klart';
      circle.classList.remove('expand');
      btn.textContent = 'Klar';
      btn.className = 'primary';
    }
  };
  tick();
  timer = setInterval(tick, 250);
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
  state.checkins.push(entry);
  persist();
  renderDone(needsSupport(entry.answer) || needsSupport(entry.word));
}

function renderDone(showSupport) {
  const line = DONE_LINES[state.checkins.length % DONE_LINES.length];
  app.innerHTML = `
    <section class="screen">
      <h1 class="center">Klart</h1>
      <p class="lead center">${esc(line)}</p>
      ${showSupport ? SUPPORT_HTML : ''}
      ${weekHtml()}
      <button class="primary" data-act="home">Till start</button>
    </section>`;
  draft = null;
}

function renderHistory() {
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

function renderSettings() {
  app.innerHTML = `
    <section class="screen">
      <h2>Inställningar</h2>
      <label class="field">Veckorytm (dagar per vecka)
        <select id="goal">
          ${[2, 3, 4, 5, 6, 7].map((n) => `<option ${n === state.settings.weeklyGoal ? 'selected' : ''}>${n}</option>`).join('')}
        </select>
      </label>
      <h3>Din data</h3>
      <p class="muted small">Allt sparas bara på den här enheten. Exportera ibland som säkerhetskopia.</p>
      <button class="secondary" data-act="export">Exportera (JSON)</button>
      <label class="secondary filebtn">Importera<input type="file" id="importfile" accept="application/json" hidden></label>
      <button class="danger" data-act="reset">Radera all data</button>
      <h3>Om appen</h3>
      <p class="muted small">Övningarna bygger på idéer från compassion focused therapy (CFT). Appen är ett stöd för daglig träning, inte en ersättning för behandling.</p>
      <a href="#" class="back" data-act="home">Tillbaka</a>
    </section>`;
  document.getElementById('goal').onchange = (e) => {
    state.settings.weeklyGoal = Number(e.target.value);
    persist();
  };
  document.getElementById('importfile').onchange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try {
      state = store.importJson(await file.text());
      persist();
      toast('Data importerad.');
      renderHome();
    } catch {
      toast('Kunde inte läsa filen.');
    }
  };
}

function renderSupport() {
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
    case 'export': {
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

if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('./sw.js').catch(() => {});
}
