// Core Zro moods (the original five), registered through the engine.
(() => {
const { INK, PAPER, sparkle } = ZRO.h;
const CORE = {
    rest: { fps: 5, frames: () => [0, 0, 1, 1, 2, 2, 2, 1, 1, 0, 0, 0].map((dy, i) => ({
      dy, glint: i === 7 || i === 8, top: i === 8 ? sparkle(121, 68 + dy, 4) : '' })) },

    wave: { fps: 8, frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((i) => ({
      dy: i % 2, mouth: i % 4 < 2 ? 5.5 : 4, tilt: -4,
      R: [[120, 100], [150, 84], [i % 2 ? 162 : 150, i % 2 ? 54 : 50]],
      top: `<path d="M56 8 h40 a10 10 0 0 1 10 10 v14 a10 10 0 0 1 -10 10 h-4 l-6 10 l-2 -10 h-28 a10 10 0 0 1 -10 -10 v-14 a10 10 0 0 1 10 -10z" transform="translate(0 ${i % 2})" fill="${PAPER}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>
        <text x="76" y="${32 + (i % 2)}" text-anchor="middle" font-family="ui-rounded,system-ui,sans-serif" font-weight="900" font-size="18" fill="${INK}">Hi</text>
        ${i % 2 ? `<path d="M172 46 l6 -3 M174 56 l7 0" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>` : ''}` })) },

    work: { fps: 10, frames: () => [0, 1, 2, 3, 4, 5].map((f) => {
      const lUp = f % 2 ? 0 : 5, rUp = f % 2 ? 5 : 0, lh = [88, 134 - lUp], rh = [110, 134 - rUp], pressed = f % 2 ? lh : rh;
      const glyphs = ['</>', '{ }', '01'].map((g, i) => { const ph = (f + i * 2) % 6;
        return `<text x="${150 + (i % 2) * 18}" y="${118 - ph * 13}" opacity="${(1 - ph / 6).toFixed(2)}" font-family="ui-monospace,monospace" font-weight="800" font-size="11" fill="${INK}">${g}</text>`; }).join('');
      return { hy: 80 + (f % 3 === 0 ? 1 : 0), tilt: 3, mouth: 1.6, mouthW: 4,
        L: [[78, 102], [70, 126], lh], R: [[120, 102], [128, 126], rh],
        mid: `<path d="M77 139 L81 110 Q99 107 117 110 L121 139 Z" fill="${INK}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>
          <circle cx="99" cy="124" r="6" fill="none" stroke="${f % 3 ? '#f2c14e' : '#fff'}" stroke-width="2"/><path d="M96 121.5 h6 l-6 5 h6" fill="none" stroke="${f % 3 ? '#f2c14e' : '#fff'}" stroke-width="1.6" stroke-linejoin="round"/>
          <rect x="46" y="138" width="108" height="8" rx="2.5" fill="${PAPER}" stroke="${INK}" stroke-width="3.5"/>
          <path d="M56 146 V184 M144 146 V184" stroke="${INK}" stroke-width="3.5" stroke-linecap="round"/>`,
        top: `<path d="M${pressed[0] - 7} ${pressed[1] - 8} l-3 -4 M${pressed[0]} ${pressed[1] - 10} v-5 M${pressed[0] + 7} ${pressed[1] - 8} l3 -4" stroke="${INK}" stroke-width="2.2" stroke-linecap="round"/>${glyphs}` };
    }) },

    ponder: { fps: 6, frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const tilt = [-6, -6, -7, -7, -8, -8, -8, -7, -7, -6, -6, -6][f];
      const dots = f < 3 ? '' : f < 6 ? '·' : f < 9 ? '· ·' : f < 11 ? '· · ·' : '?';
      return { hx: 97, tilt, mouth: 1.4, mouthW: 3, mouthX: 7,
        R: [[120, 102], [138, 128], [107, 95]], L: [[78, 102], [96, 132], [124, 126]],
        top: `${f >= 1 ? `<circle cx="126" cy="54" r="3" fill="${PAPER}" stroke="${INK}" stroke-width="2.5"/>` : ''}
          ${f >= 2 ? `<circle cx="136" cy="42" r="4.5" fill="${PAPER}" stroke="${INK}" stroke-width="2.8"/>` : ''}
          ${f >= 3 ? `<path d="M144 30 q-2 -13 12 -13 q6 -9 17 -3 q13 -2 14 10 q9 7 0 15 q-3 9 -15 6 q-8 7 -17 1 q-13 3 -13 -9 q-7 -5 2 -7z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>
            <text x="164" y="${dots === '?' ? 36 : 33}" text-anchor="middle" font-family="ui-rounded,system-ui,sans-serif" font-weight="900" font-size="${dots === '?' ? 17 : 16}" fill="${INK}">${dots}</text>` : ''}` };
    }) },

    talk: { fps: 8, frames: (o = {}) => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const mono = String(o.mono || 'N').slice(0, 1), dot = /^#[0-9a-f]{3,6}$/i.test(o.dot || '') ? o.dot : '#62d6ff';
      const k = Math.max(0, f - 2), px = 168 + k * 5, py = 84 - k * 4;
      return { tilt: 3, mouth: f % 2 ? 2 : 5, dy: f % 4 === 3 ? 1 : 0,
        R: [[120, 100], [144, 96], [166, 88]], L: [[78, 102], [62, 120], [80, 134]],
        top: `<path d="M128 14 h56 a8 8 0 0 1 8 8 v24 a8 8 0 0 1 -8 8 h-38 l-16 12 l4 -12 h-6 a8 8 0 0 1 -8 -8 v-24 a8 8 0 0 1 8 -8z" transform="translate(0 ${f % 2})" fill="${PAPER}" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>
          <path d="M136 ${35 + f % 2} h${f % 4 < 2 ? 10 : 13} m-5 -5 l5 5 l-5 5" fill="none" stroke="${INK}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
          <rect x="158" y="${23 + f % 2}" width="24" height="24" rx="7" fill="${INK}"/><circle cx="177" cy="${28 + f % 2}" r="3" fill="${dot}"/>
          <text x="170" y="${40.5 + f % 2}" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="14" fill="#fff">${mono}</text>
          ${f >= 2 ? `<g transform="translate(${px} ${py}) rotate(-24)" opacity="${(1 - k / 6).toFixed(2)}"><path d="M0 0 L16 6 L0 12 L4 6 Z" fill="${PAPER}" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/></g>
            <path d="M${px - 10} ${py + 10} l-6 3 M${px - 6} ${py + 15} l-5 3" stroke="${INK}" stroke-width="2" stroke-linecap="round" opacity="${(1 - k / 6).toFixed(2)}"/>` : ''}` };
    }) },
  };

const meta = { rest: ['Chillin', 'core', 0], wave: ['Hi', 'core', 0], work: ['Working', 'core', 1], ponder: ['Pondering', 'core', 11], talk: ['Delegating', 'core', 4] };
for (const [k, v] of Object.entries(CORE)) ZRO.define(k, { ...v, label: meta[k][0], cat: meta[k][1], still: meta[k][2] });
})();
