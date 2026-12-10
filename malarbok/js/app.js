import { planBook, pagePrompt, drawPage } from './gemini.js';
import { prepPhoto, cleanLines, toDataUrl } from './images.js';

const $ = (sel) => document.querySelector(sel);
const LS = { key: 'malarbok.key', textModel: 'malarbok.textModel', imageModel: 'malarbok.imageModel' };
const MAX_PHOTOS = 3;

const state = {
  people: [],
  book: null,
  running: null, // AbortController när något genereras
};

// ---------- hjälpare ----------
function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) if (c != null && c !== false) el.append(c);
  return el;
}

function status(msg, kind = '') {
  const el = $('#status');
  el.textContent = msg;
  el.className = 'status ' + kind;
  el.hidden = !msg;
}

const uid = () => Math.random().toString(36).slice(2, 9);
const settings = () => ({
  key: localStorage.getItem(LS.key) || '',
  textModel: localStorage.getItem(LS.textModel) || '',
  imageModel: localStorage.getItem(LS.imageModel) || '',
  clean: $('#clean').checked,
});

// ---------- nyckel ----------
function initKey() {
  const input = $('#key');
  input.value = localStorage.getItem(LS.key) || '';
  $('#text-model').value = localStorage.getItem(LS.textModel) || '';
  $('#image-model').value = localStorage.getItem(LS.imageModel) || '';
  const save = () => {
    localStorage.setItem(LS.key, input.value.trim());
    localStorage.setItem(LS.textModel, $('#text-model').value.trim());
    localStorage.setItem(LS.imageModel, $('#image-model').value.trim());
    $('#key-section').open = !input.value.trim();
  };
  for (const id of ['#key', '#text-model', '#image-model']) $(id).addEventListener('change', save);
  $('#forget-key').addEventListener('click', () => { input.value = ''; save(); });
  $('#key-section').open = !input.value;
}

// ---------- personer ----------
function addPerson() {
  state.people.push({ id: uid(), name: '', note: '', photos: [] });
  renderPeople();
  const inputs = document.querySelectorAll('.person input[name=name]');
  inputs[inputs.length - 1]?.focus();
}

function renderPeople() {
  const list = $('#people');
  list.replaceChildren(...state.people.map((p, i) => {
    const fileInput = h('input', {
      type: 'file', accept: 'image/*', multiple: true, hidden: true,
      onchange: async (e) => {
        const files = [...e.target.files].slice(0, MAX_PHOTOS - p.photos.length);
        for (const f of files) {
          try { p.photos.push(await prepPhoto(f)); } catch { status(`Kunde inte läsa ${f.name}.`, 'error'); }
        }
        renderPeople();
      },
    });
    return h('li', { class: 'person' },
      h('div', { class: 'person-head' },
        h('span', { class: 'person-num' }, String(i + 1)),
        h('input', {
          name: 'name', placeholder: 'Namn, t.ex. Ella', value: p.name, maxlength: 40, 'aria-label': 'Namn',
          oninput: (e) => { p.name = e.target.value; },
        }),
        h('button', { type: 'button', class: 'ghost', 'aria-label': `Ta bort ${p.name || 'person'}`,
          onclick: () => { state.people.splice(i, 1); renderPeople(); } }, '✕'),
      ),
      h('input', {
        name: 'note', placeholder: 'Valfritt: 5 år, alltid keps, älskar dinosaurier', value: p.note, maxlength: 120,
        'aria-label': 'Kort om personen', oninput: (e) => { p.note = e.target.value; },
      }),
      h('div', { class: 'photos' },
        p.photos.map((ph, j) => h('figure', { class: 'thumb' },
          h('img', { src: toDataUrl(ph), alt: `Foto ${j + 1} av ${p.name || 'personen'}` }),
          h('button', { type: 'button', class: 'remove', 'aria-label': 'Ta bort foto',
            onclick: () => { p.photos.splice(j, 1); renderPeople(); } }, '✕'),
        )),
        p.photos.length < MAX_PHOTOS && h('label', { class: 'add-photo' }, fileInput,
          h('span', {}, p.photos.length ? '+ Foto' : '+ Lägg till foto')),
      ),
    );
  }));
  $('#add-person').textContent = state.people.length ? '+ Lägg till en person till' : '+ Lägg till person';
}

// ---------- generering ----------
function validate() {
  const s = settings();
  if (!s.key) { $('#key-section').open = true; $('#key').focus(); return 'Lägg in din Gemini-nyckel först.'; }
  state.people = state.people.filter((p) => p.name.trim() || p.photos.length);
  renderPeople();
  if (!state.people.length) return 'Lägg till minst en person.';
  if (state.people.some((p) => !p.name.trim())) return 'Ge varje person ett namn.';
  if ($('#description').value.trim().length < 5) return 'Skriv några ord om vad boken ska handla om.';
  return '';
}

function setRunning(ctrl) {
  state.running = ctrl;
  $('#create').disabled = !!ctrl;
  $('#stop').hidden = !ctrl;
  document.querySelectorAll('.redraw').forEach((b) => { b.disabled = !!ctrl; });
}

async function createBook() {
  const problem = validate();
  if (problem) return status(problem, 'error');
  const ctrl = new AbortController();
  setRunning(ctrl);
  const s = settings();
  const people = state.people.map((p) => ({ ...p, name: p.name.trim(), note: p.note.trim() }));
  const pageCount = Number($('#pages').value);
  try {
    status('Hittar på en liten berättelse …');
    const plan = await planBook(s.key, { people, description: $('#description').value.trim(), pageCount, textModel: s.textModel }, ctrl.signal);
    state.book = {
      ...plan,
      people,
      photosBlocked: false,
      pages: [{ kind: 'cover', caption: '', scene: '' }, ...plan.pages.map((p) => ({ kind: 'page', ...p }))],
    };
    renderBook();
    $('#book-section').scrollIntoView({ behavior: 'smooth' });
    let failed = 0;
    for (const [i, page] of state.book.pages.entries()) {
      status(`Ritar ${i === 0 ? 'omslaget' : `sida ${i} av ${state.book.pages.length - 1}`} …`);
      if (!(await drawOne(page, ctrl.signal))) failed++;
      if (ctrl.signal.aborted) break;
    }
    if (ctrl.signal.aborted) status('Stoppad. Sidor som inte hann ritas kan ritas med "Rita om".');
    else if (failed) status(`Klar, men ${failed} sida/sidor misslyckades. Tryck "Rita om" på dem.`, 'error');
    else status('Klar! Skriv ut eller spara som PDF.', 'ok');
  } catch (err) {
    status(ctrl.signal.aborted ? 'Stoppad.' : 'Något gick fel: ' + err.message, ctrl.signal.aborted ? '' : 'error');
  } finally {
    setRunning(null);
  }
}

// Ritar en sida. Om Googles filter stoppar anropet med fotona (vanligt med barn på bild)
// provas samma sida igen med bara den skrivna beskrivningen av personerna.
async function drawOne(page, signal) {
  const book = state.book;
  const s = settings();
  const hasPhotos = book.people.some((p) => p.photos.length);
  const usePhotos = hasPhotos && !book.photosBlocked;
  const cover = page.kind === 'cover' ? null : book.pages[0].raw || null;
  page.busy = true; page.error = '';
  renderBook();
  try {
    const prompt = pagePrompt({
      kind: page.kind, scene: page.scene, theme: book.theme, people: book.people,
      appearance: book.appearance, withPhotos: usePhotos, withCover: !!cover,
    });
    page.raw = await drawPage(s.key, { prompt, people: book.people, withPhotos: usePhotos, cover, imageModel: s.imageModel }, signal);
    page.src = s.clean ? await cleanLines(page.raw) : toDataUrl(page.raw);
    return true;
  } catch (err) {
    if (signal.aborted) { page.error = 'Stoppad.'; return false; }
    if (err.blocked && usePhotos) {
      book.photosBlocked = true;
      book.notice = 'Googles filter tog inte emot fotona, så personerna ritas utifrån en skriven beskrivning i stället. Likheten blir lägre.';
      page.busy = false;
      return drawOne(page, signal);
    }
    page.error = err.message;
    return false;
  } finally {
    page.busy = false;
    renderBook();
  }
}

async function redraw(page) {
  const ctrl = new AbortController();
  setRunning(ctrl);
  status('Ritar om …');
  const ok = await drawOne(page, ctrl.signal);
  setRunning(null);
  status(ok ? 'Klar.' : 'Det gick inte den här gången: ' + page.error, ok ? 'ok' : 'error');
}

// ---------- boken ----------
function renderBook() {
  const book = state.book;
  $('#book-section').hidden = !book;
  if (!book) return;
  $('#print').disabled = !book.pages.some((p) => p.src);
  $('#notice').textContent = book.notice || '';
  $('#notice').hidden = !book.notice;
  const total = book.pages.length - 1;
  $('#book').replaceChildren(...book.pages.map((page, i) => {
    const cover = page.kind === 'cover';
    const picture = page.src
      ? h('img', { class: 'art', src: page.src, alt: cover ? 'Omslagsbild att färglägga' : page.caption })
      : h('div', { class: 'art placeholder' + (page.error ? ' failed' : '') },
        page.busy ? h('span', { class: 'spinner', 'aria-hidden': 'true' }) : null,
        h('span', {}, page.busy ? 'Ritar …' : page.error ? page.error : 'Väntar på sin tur'));
    return h('article', { class: 'sheet' + (cover ? ' cover' : '') + (page.src ? '' : ' empty') },
      cover && h('h1', { class: 'book-title', contenteditable: 'true', spellcheck: 'false',
        oninput: (e) => { book.title = e.target.textContent; } }, book.title),
      picture,
      cover
        ? h('p', { class: 'owner' }, 'Den här boken tillhör: ', h('span', { class: 'line' }))
        : h('p', { class: 'caption', contenteditable: 'true',
          oninput: (e) => { page.caption = e.target.textContent; } }, page.caption),
      !cover && h('p', { class: 'page-num' }, String(i)),
      h('div', { class: 'tools' },
        h('span', { class: 'label' }, cover ? 'Omslag' : `Sida ${i} av ${total}`),
        !cover && h('details', {},
          h('summary', {}, 'Ändra bilden'),
          h('textarea', { rows: 3, 'aria-label': 'Vad bilden ska visa (engelska fungerar bäst)',
            oninput: (e) => { page.scene = e.target.value; } }, page.scene),
        ),
        h('button', { type: 'button', class: 'redraw', disabled: !!state.running || page.busy, onclick: () => redraw(page) }, 'Rita om'),
      ),
    );
  }));
}

// ---------- start ----------
initKey();
addPerson();
$('#add-person').addEventListener('click', addPerson);
$('#create').addEventListener('click', createBook);
$('#stop').addEventListener('click', () => state.running?.abort());
$('#print').addEventListener('click', () => window.print());
