// När coachen körs inuti Android-appen Korren (mappen snigel/) finns window.Korren.
// Då ersätter ekorren och nötförrådet växten. På webben är `bro` null och inget ändras.
export const bro = window.Korren ?? null;

export const NOTTER_PER_CHECKIN = 3;
const MAX_RITADE = 24;

export function companionHtml(esc, { nya = 0 } = {}) {
  const n = bro.notter();
  const namn = esc(bro.namn());
  const text = n === 0 ? `${namn} har ett tomt förråd. En check-in ger ${NOTTER_PER_CHECKIN} nötter, en paus ger en.`
    : nya ? `${namn} gömde ${nya} nötter. Nu har ni ${n}.`
    : `Ni har ${n} ${n === 1 ? 'nöt' : 'nötter'} i förrådet.`;
  const ritade = Math.min(n, MAX_RITADE);
  const notter = Array.from({ length: ritade }, (_, i) =>
    `<img src="not.svg" alt="" class="${i >= ritade - nya ? 'ny' : ''}">`).join('');
  return `<div class="kompis"><img class="ekorre" src="korre.svg" alt="${namn}, en ekorre">
    <div class="notter" aria-hidden="true">${notter}</div>
    <p class="muted small center">${text}</p></div>`;
}

// Namn och nötter ligger i Android-appen, inte i coachens data. De följer med i exportfilen under `korren`.
export const medKompis = (json) =>
  JSON.stringify({ ...JSON.parse(json), korren: { notter: bro.notter(), namn: bro.namn() } }, null, 2);

export function aterstallKompis(data) {
  const { notter, namn } = data.korren ?? {};
  delete data.korren;
  if (Number.isInteger(notter) && notter >= 0 && notter < 1e6) bro.aterstall(notter, typeof namn === 'string' ? namn : '');
}
