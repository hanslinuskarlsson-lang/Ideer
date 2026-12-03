// v0.3: En lågmäld växt som växer med antalet dagar du checkat in.
// Den vissnar aldrig och straffar inte uppehåll – den väntar bara.

// Milstolpar (antal check-in-dagar) och vad som händer då.
const MILESTONES = [
  [1, 'Ett frö har grott.'],
  [2, 'Det första bladet.'],
  [4, 'Ett nytt blad.'],
  [6, 'Stjälken sträcker på sig.'],
  [8, 'Ett nytt blad.'],
  [12, 'Ett nytt blad.'],
  [16, 'Den står stadigare nu.'],
  [21, 'En knopp.'],
  [30, 'Den första blomman.'],
  [45, 'En blomma till.'],
  [60, 'En blomma till.'],
  [80, 'En blomma till.'],
  [100, 'Full blom.'],
];

export function plantDays(checkins) {
  return new Set(checkins.map((c) => c.date)).size;
}

export function milestoneFor(days) {
  const m = MILESTONES.find(([d]) => d === days);
  return m ? m[1] : null;
}

export function nextMilestone(days) {
  const m = MILESTONES.find(([d]) => d > days);
  return m ? m[0] : null;
}

function leafCount(days) {
  if (days < 2) return 0;
  // ungefär ett blad var annan dag i början, sedan långsammare, max 10
  return Math.min(10, Math.floor(Math.sqrt(days * 3)) - 1);
}

function flowerCount(days) {
  return [30, 45, 60, 80, 100].filter((d) => days >= d).length;
}

// Returnerar SVG-markup. `grow` animerar fram det senaste tillskottet.
export function plantSvg(days, { grow = false } = {}) {
  const groundY = 150;
  const h = days === 0 ? 0 : Math.min(108, 10 + Math.sqrt(days) * 13);
  const top = groundY - h;
  // svag böj i stjälken
  const bend = Math.min(10, h / 10);
  const stem = `M100 ${groundY} Q${100 + bend} ${groundY - h / 2} ${100 - bend / 3} ${top}`;

  const leaves = [];
  const n = leafCount(days);
  for (let i = 0; i < n; i++) {
    const t = (i + 1) / (n + 1.2);
    const y = groundY - h * t;
    const x = 100 + bend * 0.9 * Math.sin(Math.PI * t) - (bend / 3) * t;
    const side = i % 2 === 0 ? -1 : 1;
    const size = 13 + Math.min(9, days / 6) - t * 4;
    const angle = side * (50 - t * 15);
    const last = grow && i === n - 1;
    leaves.push(`<g transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${angle.toFixed(0)})">
      <path class="leaf ${last ? 'grow' : ''}" d="M0 0 C ${(size * 0.35).toFixed(1)} ${(-size * 0.45).toFixed(1)}, ${(size * 0.35).toFixed(1)} ${(-size * 0.9).toFixed(1)}, 0 ${(-size * 1.3).toFixed(1)} C ${(-size * 0.35).toFixed(1)} ${(-size * 0.9).toFixed(1)}, ${(-size * 0.35).toFixed(1)} ${(-size * 0.45).toFixed(1)}, 0 0 Z"/>
    </g>`);
  }

  const flowers = [];
  const fc = flowerCount(days);
  const tipX = 100 - bend / 3;
  if (days >= 21 && fc === 0) {
    flowers.push(`<ellipse class="bud ${grow && days === 21 ? 'grow' : ''}" cx="${tipX}" cy="${top - 5}" rx="5" ry="7"/>`);
  }
  const spots = [[0, 0], [-22, 26], [20, 40], [-18, 58], [16, 70]];
  for (let i = 0; i < fc; i++) {
    const [dx, dy] = spots[i];
    const cx = tipX + dx;
    const cy = top - 6 + dy;
    if (i > 0) flowers.push(`<path class="stem" d="M${tipX + dx * 0.15} ${cy + 10} Q${cx - dx * 0.3} ${cy + 6} ${cx} ${cy}"/>`);
    const petals = Array.from({ length: 5 }, (_, k) => {
      const a = (k / 5) * Math.PI * 2;
      return `<circle class="petal" cx="${(cx + Math.cos(a) * 6).toFixed(1)}" cy="${(cy + Math.sin(a) * 6).toFixed(1)}" r="5"/>`;
    }).join('');
    const last = grow && i === fc - 1;
    flowers.push(`<g class="flower ${last ? 'grow' : ''}" style="transform-origin:${cx}px ${cy}px">${petals}<circle class="center" cx="${cx}" cy="${cy}" r="3.5"/></g>`);
  }

  const seed = days === 0
    ? `<ellipse class="seed" cx="100" cy="${groundY - 2}" rx="5" ry="3.5"/>`
    : '';

  return `<svg class="plant" viewBox="0 0 200 200" role="img" aria-label="En växt efter ${days} check-in-dagar">
    <g class="sway" style="transform-origin:100px ${groundY}px">
      ${days > 0 ? `<path class="stem ${grow && days === 1 ? 'grow' : ''}" d="${stem}"/>` : ''}
      ${leaves.join('')}
      ${flowers.join('')}
    </g>
    ${seed}
    <path class="soil" d="M62 ${groundY} Q100 ${groundY - 7} 138 ${groundY} Z"/>
    <path class="pot" d="M60 ${groundY} L140 ${groundY} L132 192 L68 192 Z"/>
    <rect class="pot-rim" x="56" y="${groundY - 1}" width="88" height="9" rx="3"/>
  </svg>`;
}
