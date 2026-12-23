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
