// PACK A — work & status moods (25 frame-by-frame animations, cat 'work').
// Stage 200x200 · Zro at x≈99, feet y≈184, head (99,76) r17, shoulders (78,102)/(120,102).
// Every frame is a hand-posed key (no tweening). Only constant strings go into text().
(() => {
  const { INK, PAPER, GOLD, RED, BLUE, GREEN, SKY, n, path, circle, rect, text, sparkle, star, bubble, motion, sweat } = ZRO.h;

  // ---------- local drawing kit ----------
  const AL = (x, y, ex, ey) => [[78, 102], [ex ?? (78 + x) / 2 - 12, ey ?? (102 + y) / 2 + 8], [x, y]];
  const AR = (x, y, ex, ey) => [[120, 102], [ex ?? (120 + x) / 2 + 12, ey ?? (102 + y) / 2 + 8], [x, y]];
  const pts = (cx, cy, rx, ry, a0, a1, steps = 16) => {
    let d = '';
    for (let i = 0; i <= steps; i++) { const a = (a0 + (a1 - a0) * i / steps) * Math.PI / 180; d += `${i ? 'L' : 'M'}${n(cx + Math.cos(a) * rx)} ${n(cy + Math.sin(a) * ry)} `; }
    return d;
  };
  const g = (inner, tf) => `<g transform="${tf}">${inner}</g>`;
  const gear = (cx, cy, r, rot, fill = GOLD) => {
    let d = '';
    const T = 8;
    for (let i = 0; i < T * 2; i++) {
      const a = (rot + i * 180 / T) * Math.PI / 180, b = (rot + (i + 1) * 180 / T) * Math.PI / 180, rr = i % 2 ? r : r * 1.28;
      d += `${i ? 'L' : 'M'}${n(cx + Math.cos(a) * rr)} ${n(cy + Math.sin(a) * rr)} L${n(cx + Math.cos(b) * rr)} ${n(cy + Math.sin(b) * rr)} `;
    }
    return path(d + 'Z', { fill, w: 2.6 }) + circle(cx, cy, r * .38, { w: 2.4 });
  };
  const cloud = (cx, cy, s = 1, sy = 1, fill = PAPER) => `<path transform="translate(${n(cx)} ${n(cy)}) scale(${n(s)} ${n(s * sy)})" d="M-26 12 q-13 0 -13 -11 q0 -11 13 -10 q2 -14 17 -13 q10 -10 22 -1 q14 -2 15 12 q12 2 10 12 q-1 11 -12 11 z" fill="${fill}" stroke="${INK}" stroke-width="${n(3 / s)}" stroke-linejoin="round"/>`;
  const okc = (cx, cy, r = 8) => circle(cx, cy, r, { fill: GREEN, w: 2.4 }) + path(`M${n(cx - r * .45)} ${n(cy + r * .02)} L${n(cx - r * .1)} ${n(cy + r * .38)} L${n(cx + r * .48)} ${n(cy - r * .35)}`, { stroke: '#fff', w: Math.max(2, r * .3) });
  const arrow = (cx, cy, s = 1, rot = 0, fill = BLUE) => `<polygon transform="translate(${n(cx)} ${n(cy)}) rotate(${rot}) scale(${n(s)})" points="0,-11 10,0 4,0 4,10 -4,10 -4,0 -10,0" fill="${fill}" stroke="${INK}" stroke-width="${n(2.4 / s)}" stroke-linejoin="round"/>`;
  const doc = (x, y, w, hh, rows = 3, o = {}) => {
    let s = `<path d="M${n(x)} ${n(y)} h${n(w - 8)} l8 8 v${n(hh - 8)} h${n(-w)} z" fill="${o.fill || PAPER}" stroke="${INK}" stroke-width="${o.sw ?? 2.6}" stroke-linejoin="round"/><path d="M${n(x + w - 8)} ${n(y)} v8 h8" fill="none" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>`;
    for (let i = 0; i < rows; i++) s += path(`M${n(x + 5)} ${n(y + 10 + i * (hh - 14) / Math.max(1, rows))} h${n((w - 14) * (i % 2 ? .7 : 1))}`, { w: 2, stroke: '#777' });
    return o.rot ? g(s, `rotate(${o.rot} ${n(x + w / 2)} ${n(y + hh / 2)})`) : s;
  };
  const puff = (x, y, r, op = 1) => circle(x, y, r, { fill: '#eee', w: 2.4, op });
  const impact = (x, y, r = 14) => [0, 45, 90, 135, 180, 225, 270, 315].map((a) => { const c = Math.cos(a * Math.PI / 180), s = Math.sin(a * Math.PI / 180); return path(`M${n(x + c * r)} ${n(y + s * r)} L${n(x + c * (r + 7))} ${n(y + s * (r + 7))}`, { w: 2.4 }); }).join('');
  const splat = (x, y, s = 1, fill = GREEN) => `<path transform="translate(${n(x)} ${n(y)}) scale(${n(s)} ${n(s * .5)})" d="M-20 0 q-6 -10 4 -9 q-2 -12 8 -6 q4 -12 10 -2 q8 -8 10 2 q12 -2 6 8 q10 6 -2 9 q2 9 -8 5 q-6 8 -10 0 q-10 6 -10 -2 q-12 0 -8 -5z" fill="${fill}" stroke="${INK}" stroke-width="${n(2.4 / s)}" stroke-linejoin="round"/>`;
  const bugAt = (x, y, f) => {
    const leg = f % 2 ? 3 : -3;
    return path(`M${x - 6} ${y} l${-2 + leg} 6 M${x} ${y + 1} l${-leg} 6 M${x + 6} ${y} l${2 + leg} 6`, { w: 2 }) +
      `<ellipse cx="${x}" cy="${y - 3}" rx="11" ry="7" fill="${RED}" stroke="${INK}" stroke-width="2.4"/>` + path(`M${x} ${y - 10} v13`, { w: 1.8 }) +
      circle(x - 12, y - 4, 4.5, { fill: INK, w: 1.5 }) + path(`M${x - 14} ${y - 8} l-4 -6 M${x - 11} ${y - 8} l-1 -7`, { w: 1.6 }) +
      circle(x - 13, y - 5, 1.2, { fill: '#fff', w: 0 });
  };
  const pencil = (tx, ty, ang = -55, len = 26, col = GOLD) => g(
    `<path d="M0 0 L6 -3 L${len} -3 L${len} 3 L6 3 Z" fill="${col}" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/><path d="M0 0 L6 -3 L6 3 Z" fill="${INK}"/><rect x="${len - 4}" y="-3" width="5" height="6" fill="#ff9fb8" stroke="${INK}" stroke-width="2"/>`,
    `translate(${n(tx)} ${n(ty)}) rotate(${ang})`);
  const marker = (tx, ty, ang = 125, col = RED) => g(
    `<path d="M0 0 L7 -4 L7 4 Z" fill="${col}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/><rect x="7" y="-5" width="24" height="10" rx="2" fill="${col}" stroke="${INK}" stroke-width="2.4"/><rect x="25" y="-5" width="7" height="10" rx="2" fill="${INK}"/>`,
    `translate(${n(tx)} ${n(ty)}) rotate(${ang + 180})`);
  const wavy = (x, y, len) => { let d = `M${n(x)} ${n(y)}`; for (let i = 0; i < len; i += 6) d += ` q1.5 -4 3 0 q1.5 4 3 0`; return path(d, { w: 2, stroke: '#333' }); };
  const desk = (y = 140) => rect(40, y, 120, 8, { r: 2.5 }) + path(`M50 ${y + 8} V184 M150 ${y + 8} V184`, { w: 3.5 });
  const sticks = (x, y, k) => path(`M${x} ${y} l-3 -4 M${x + 6} ${y - 2} v-5 M${x + 12} ${y} l3 -4`, { w: 2.2, op: k });

  // =========================================================================================
  // 1) typing-fast — hands hammer a keyboard, TAK TAK, keycaps fly, keyboard starts to smoke.
  ZRO.define('typing-fast', {
    label: 'Typing fast', cat: 'work', fps: 12, still: 5,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const lx = [84, 90, 82, 92, 86, 82, 90, 84][f], rx = [112, 106, 116, 108, 114, 110, 104, 116][f];
      const ld = f % 2 === 0, ly = ld ? 132 : 122, ry = ld ? 122 : 132, hot = f >= 4;
      const press = ld ? [lx, ly] : [rx, ry];
      const kb = `<path d="M66 130 L134 130 L140 140 L60 140 Z" fill="#ddd" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
        [0, 1, 2, 3, 4, 5, 6].map((i) => rect(68 + i * 9.5, 132.5, 6, 3.5, { r: 1, w: 1.4, fill: (i === (f * 3) % 7) ? GOLD : PAPER })).join('');
      const cap = hot ? rect(press[0] + (ld ? -16 : 10), press[1] - 26 - (f % 3) * 6, 7, 7, { r: 1.5, w: 2, rot: f * 25, fill: GOLD }) : '';
      const smoke = f >= 6 ? path(`M${70 + f} 126 q-4 -6 0 -12 q4 -6 0 -12 M${126 - f} 124 q4 -6 0 -12 q-4 -6 0 -12`, { w: 2.2, stroke: '#888' }) : '';
      return {
        hy: 81, hx: 99, tilt: 4, dy: f % 2, brows: 'angry', mouthShape: hot ? 'grin' : 'flat', mouth: 2, mouthW: 4,
        L: AL(lx, ly, 66, 124), R: AR(rx, ry, 132, 124),
        mid: desk(140) + kb,
        top: path(`M${press[0] - 8} ${press[1] - 8} l-3 -4 M${press[0]} ${press[1] - 10} v-5 M${press[0] + 8} ${press[1] - 8} l3 -4`, { w: 2.2 }) +
          text(ld ? 40 : 160, ld ? 108 : 104, ld ? 'TAK' : 'TAK!', { size: ld ? 12 : 14, rot: ld ? -12 : 10 }) +
          motion(ld ? 54 : 150, 122, 9, ld ? 'left' : 'right') + cap + smoke + (f === 7 ? sweat(124, 64, 1) : ''),
      };
    }),
  });

  // 2) reading-docs — peers over shades at an open book, scans left→right, flips a page, "oh!".
  ZRO.define('reading-docs', {
    label: 'Reading docs', cat: 'work', fps: 6, still: 3,
    frames: () => {
      const keys = [
        { hx: 95, tilt: -6, page: 0 }, { hx: 95, tilt: -6, page: 0 }, { hx: 98, tilt: -2, page: 0 }, { hx: 102, tilt: 4, page: 0 },
        { hx: 103, tilt: 6, page: 0 }, { hx: 102, tilt: 5, page: 1 }, { hx: 99, tilt: 0, page: 2 }, { hx: 97, tilt: -3, page: 3 },
        { hx: 95, tilt: -6, page: 0, oh: 1 }, { hx: 95, tilt: -6, page: 0, oh: 1 },
      ];
      return keys.map((k, i) => {
        const pageL = `<path d="M72 108 L99 113 L99 144 L72 139 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        const pageR = `<path d="M99 113 L126 108 L126 139 L99 144 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        const linesL = [0, 1, 2, 3].map((j) => path(`M76 ${n(116 + j * 6)} L${j === 3 ? 88 : 95} ${n(117 + j * 6)}`, { w: 1.8, stroke: '#777' })).join('');
        const linesR = [0, 1, 2, 3].map((j) => path(`M103 ${n(117 + j * 6)} L${j === 1 ? 112 : 122} ${n(116 + j * 6)}`, { w: 1.8, stroke: '#777' })).join('');
        const cover = `<path d="M69 106 L99 111 L129 106 L129 142 L99 147 L69 142 Z" fill="${BLUE}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        let flip = '';
        if (k.page === 1) flip = `<path d="M99 113 L120 100 L122 131 L99 144 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        if (k.page === 2) flip = `<path d="M99 113 L101 96 L101 127 L99 144 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        if (k.page === 3) flip = `<path d="M99 113 L78 102 L76 133 L99 144 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
        const rh = k.page === 1 ? [118, 102] : k.page === 2 ? [104, 98] : k.page === 3 ? [86, 104] : [126, 132];
        return {
          hx: k.hx, hy: 79, tilt: k.tilt, shades: 'low', eyes: k.oh ? 'wide' : 'open', brows: k.oh ? 'up' : undefined,
          mouthShape: k.oh ? 'o' : 'flat', mouth: k.oh ? 3.5 : 2, mouthW: k.oh ? 3.5 : 3,
          L: AL(72, 132, 62, 124), R: AR(rh[0], rh[1], k.page ? 136 : 134, k.page ? 116 : 124),
          mid: cover + pageL + pageR + linesL + (k.page ? '' : linesR) + flip,
          top: (k.page === 3 ? motion(70, 98, 8, 'left') : '') + (k.oh ? text(150, 62, '!', { size: 22 }) + sparkle(160, 52, 4) : ''),
        };
      });
    },
  });

  // 3) searching — sweeps a big magnifier side to side, then leans in: found it (glint + !).
  ZRO.define('searching', {
    label: 'Searching', cat: 'work', fps: 7, still: 8,
    frames: () => {
      const H = [[128, 118], [142, 110], [156, 112], [164, 120], [150, 110], [136, 114], [146, 104], [152, 98], [152, 96], [152, 98]];
      return H.map(([x, y], i) => {
        const found = i >= 7, lx = x + 15, ly = y - 17, r = found ? 17 : 15;
        const lens = path(`M${x} ${y} L${n(lx - r * .7)} ${n(ly + r * .7)}`, { w: 7 }) + path(`M${x} ${y} L${n(lx - r * .7)} ${n(ly + r * .7)}`, { w: 3, stroke: '#8a5a2b' }) +
          circle(lx, ly, r, { fill: '#dff4ff', w: 4 }) +
          (found ? star(lx, ly + 1, 9) : '') +
          path(`M${n(lx - r * .55)} ${n(ly - r * .2)} Q${n(lx - r * .45)} ${n(ly - r * .6)} ${n(lx - r * .1)} ${n(ly - r * .65)}`, { stroke: '#fff', w: 3 });
        const dir = [0, 1, 1, 1, -1, -1, 1, 0, 0, 0][i];
        return {
          rot: [-1, 1, 3, 4, 1, -2, 2, 4, 5, 4][i], tilt: [2, 5, 8, 10, 6, 2, 8, 10, 10, 10][i], hx: 101,
          mouthShape: found ? 'smile' : 'flat', mouth: found ? 3 : 2, mouthW: 3, glint: found, brows: found ? 'up' : undefined,
          L: AL(80, 140, 60, 124), R: AR(x, y, x + 6, y + 22),
          over: lens + (found ? sparkle(lx + 20, ly - 14, 5) + sparkle(lx - 18, ly - 20, 3) : ''),
          top: (dir && !found ? motion(dir > 0 ? x - 4 : x + 38, ly, 9, dir > 0 ? 'left' : 'right') : '') +
            (i === 7 ? text(122, 40, '!', { size: 24 }) : i > 7 ? text(122, 38, '!', { size: 20 }) : ''),
        };
      });
    },
  });

  // 4) debugging — a bug crawls in, Zro spots it, winds up a stomp: SPLAT. Smug glint.
  ZRO.define('debugging', {
    label: 'Debugging', cat: 'work', fps: 8, still: 6,
    frames: () => {
      const bx = [178, 170, 162, 154, 148, 144, 140, 140, 140, 140, 140, 140];
      return bx.map((x, i) => {
        let F, extra = {};
        if (i === 4) F = [[84, 180], [124, 164]];
        else if (i === 5) F = [[84, 180], [128, 152]];
        else if (i === 6 || i === 7) F = [[84, 180], [136, 180]];
        else if (i === 8) F = [[84, 180], [128, 180]];
        else F = [[84, 180], [114, 180]];
        const bug = i < 6 ? bugAt(x, 180, i) : '';
        const goo = i >= 6 ? splat(140, 186, i === 6 ? 1.15 : 1, GREEN) : '';
        if (i === 2) extra = { shades: 'low', eyes: 'wide', brows: 'up', tilt: 10 };
        if (i === 3) extra = { brows: 'angry', tilt: 8, mouthShape: 'frown' };
        if (i === 4) extra = { brows: 'angry', tilt: 6, rot: -3, L: AL(56, 118), R: AR(146, 112), mouthShape: 'grin', mouth: 2 };
        if (i === 5) extra = { brows: 'angry', tilt: 6, rot: -5, lift: 3, L: AL(54, 108), R: AR(148, 104), mouthShape: 'grin', mouth: 2 };
        if (i === 6) extra = { sy: .92, sx: 1.04, rot: 2, tilt: 6, brows: 'angry', L: AL(58, 138), R: AR(146, 136), mouth: 6 };
        if (i === 7) extra = { sy: .97, rot: 1, tilt: 6, brows: 'angry', mouth: 4 };
        if (i >= 8) extra = { tilt: i === 8 ? 4 : -4, glint: i === 9, mouthShape: 'smile', mouth: 3, L: AL(88, 128, 70, 132), R: AR(110, 128, 128, 132) };
        return {
          F, ...extra,
          back: bug + goo,
          top: (i === 5 ? text(150, 120, '!', { size: 20 }) : '') +
            (i === 6 ? impact(140, 176, 16) + text(150, 150, 'SPLAT!', { size: 20, rot: -8, fill: GREEN }) : '') +
            (i === 7 ? text(150, 152, 'SPLAT!', { size: 17, rot: -8, fill: GREEN }) : '') +
            (i >= 8 && i <= 9 ? path('M80 118 l-6 -4 M118 118 l6 -4', { w: 2.2 }) + (i === 9 ? sparkle(124, 66, 4) : '') : '') +
            (i >= 10 ? text(150, 150, 'fixed', { size: 13, op: i === 10 ? 1 : .5 }) : ''),
        };
      });
    },
  });

  // 5) compiling — cranks a gear box; progress bar fills; DONE with sparkle.
  ZRO.define('compiling', {
    label: 'Compiling', cat: 'work', fps: 8, still: 7,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const done = f >= 10, a = done ? 270 : f * 60, cx = 152, cy = 142;
      const kx = cx + Math.cos(a * Math.PI / 180) * 16, ky = cy + Math.sin(a * Math.PI / 180) * 16;
      const pct = done ? 100 : Math.round(f / 10 * 100);
      const box = rect(130, 128, 46, 54, { r: 4, fill: '#ddd' }) + gear(cx, cy, 10, a / 2) + path(`M${cx} ${cy} L${n(kx)} ${n(ky)}`, { w: 4 });
      const bar = rect(22, 12, 156, 18, { r: 6 }) + (pct ? rect(24.5, 14.5, 151 * pct / 100, 13, { r: 4, w: 0, fill: done ? GREEN : GOLD }) : '') +
        text(100, 25, done ? 'DONE' : `${pct}%`, { size: 12 });
      const smoke = !done && f % 2 ? puff(140 + (f % 4) * 3, 120 - (f % 3) * 3, 4) + puff(148, 112 - (f % 3) * 2, 3) : '';
      const dy = done ? 0 : ky > cy ? 2 : 0;
      return {
        dy, tilt: done ? -3 : 6, brows: done ? undefined : 'angry',
        mouthShape: done ? 'grin' : f % 3 === 1 ? 'tongue' : 'flat', mouth: 2, mouthW: 4, glint: f === 11,
        L: done ? AL(48, 74, 50, 102) : AL(80, 140, 62, 126), R: done ? AR(kx, ky - dy, 140, 132) : AR(kx, ky - dy, 142, 112),
        back: box, top: bar + smoke + (done ? sparkle(30, 44, 5) + sparkle(170, 44, 5) + star(46, 64, 6) : motion(cx + 26, cy, 6, 'right')),
      };
    }),
  });

  // 6) running-tests — points down a test list; green checks pop one by one (overshoot); fist pump.
  ZRO.define('running-tests', {
    label: 'Running tests', cat: 'work', fps: 8, still: 11,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const dx = -16, rows = [46, 68, 90, 112, 134], cur = Math.min(4, Math.floor(f / 2));
      let board = rect(126, 28, 64, 124, { r: 6, fill: INK });
      rows.forEach((y, i) => {
        const doneAt = 1 + i * 2;
        board += path(`M134 ${y} h${i % 2 ? 22 : 30}`, { stroke: '#888', w: 4 });
        if (f >= doneAt) board += okc(178, y, f === doneAt ? 10 : 7.5);
        else board += circle(178, y, 6, { fill: '#555', stroke: '#888', w: 2 });
      });
      const all = f === 11;
      const target = rows[cur];
      const hand = all ? [140, 62] : [128 - dx, target + 8];
      return {
        dx, lift: all ? 6 : 0, tilt: all ? -4 : 4, mouthShape: all ? 'grin' : 'smile', mouth: all ? 3 : 2, glint: all,
        L: all ? AL(56, 112, 54, 132) : AL(80, 140, 62, 126), R: AR(hand[0], hand[1], all ? 146 : 132, all ? 96 : (102 + hand[1]) / 2 + 8),
        over: all ? '' : path(`M${hand[0] + 5} ${hand[1] - 2} l9 -4`, { w: 5 }) + path(`M${hand[0] + 5} ${hand[1] - 2} l9 -4`, { w: 2, stroke: PAPER }),
        top: board + (all ? text(158, 20, 'PASS', { size: 16, fill: GREEN }) + sparkle(116, 24, 4) + star(190, 160, 5) : text(158, 22, 'tests', { size: 12 })),
      };
    }),
  });

  // 7) reviewing — clipboard in one hand, pen ticks each line; satisfied nod.
  ZRO.define('reviewing', {
    label: 'Reviewing', cat: 'work', fps: 7, still: 5,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const lines = [116, 126, 136, 146], li = Math.min(3, Math.floor(f / 2)), down = f % 2 === 1 && f < 8;
      const ticks = lines.map((y, i) => (i * 2 + 1 <= f && f >= 1 && (i < li || (i === li && down)) || (f >= 8)) ? path(`M106 ${y - 2} l3 3 l6 -7`, { w: 2.6, stroke: GREEN }) : '').join('');
      const tip = f >= 8 ? [116, 102 + (f === 9 ? 0 : 4)] : [down ? 110 : 112, lines[li] + (down ? 0 : -8)];
      const board = rect(70, 104, 50, 50, { r: 4, fill: '#c98b4a' }) + rect(74, 108, 42, 43, { r: 2 }) + rect(87, 100, 16, 8, { r: 2, fill: GOLD, w: 2.4 }) +
        lines.map((y) => path(`M78 ${y} h${22}`, { w: 2, stroke: '#777' })).join('') + ticks;
      return {
        hx: 96, hy: 79, tilt: f >= 8 ? (f === 8 ? 4 : -2) : 8, dy: down ? 1 : 0, mouthShape: f >= 8 ? 'smile' : 'flat', mouth: 2.5, mouthW: 3,
        brows: f === 4 ? 'up' : undefined, glint: f === 9,
        L: AL(72, 146, 58, 132), R: AR(tip[0] + 9, tip[1] + 9, 140, 132),
        mid: board, over: pencil(tip[0], tip[1], 40, 24, BLUE),
        top: f === 4 ? text(150, 60, 'hmm', { size: 12 }) : f === 9 ? sparkle(124, 64, 4) + text(150, 60, 'LGTM', { size: 13, fill: GREEN }) : '',
      };
    }),
  });

  // 8) approving — winds a stamp up high, SLAM, lifts it: big green APPROVED.
  ZRO.define('approving', {
    label: 'Approving', cat: 'work', fps: 8, still: 7,
    frames: () => {
      const H = [[146, 106], [148, 82], [150, 62], [150, 62], [156, 120], [156, 122], [152, 92], [150, 96], [148, 100], [148, 102]];
      return H.map(([x, y], i) => {
        const stamp = rect(x - 3, y - 18, 6, 18, { r: 2, fill: '#8a5a2b', w: 2.4 }) + circle(x, y - 20, 6, { fill: RED, w: 2.4 }) + rect(x - 13, y + 4, 26, 8, { r: 2, fill: '#555', w: 2.6 }) + rect(x - 10, y + 12, 20, 4, { r: 1, fill: GREEN, w: 2 });
        const tableY = i === 4 ? 152 : 150;
        const table = `<path d="M128 ${tableY - 14} L188 ${tableY - 14} L192 ${tableY} L124 ${tableY} Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` + rect(122, tableY, 72, 6, { r: 2, fill: '#c98b4a' }) + path(`M128 ${tableY + 6} V184 M188 ${tableY + 6} V184`, { w: 3.5 });
        const showMark = i >= 6, ms = i === 6 ? 1.25 : 1;
        const mark = showMark ? g(rect(-26, -9, 52, 18, { r: 3, fill: 'none', stroke: GREEN, w: 3 }) + text(0, 5, 'APPROVED', { size: 10.5, fill: GREEN }), `translate(158 ${tableY - 7}) rotate(-6) scale(${ms})`) : '';
        const up = i >= 1 && i <= 3, slam = i === 4 || i === 5;
        return {
          dy: up ? -2 : slam ? 3 : 0, lift: i === 2 || i === 3 ? 3 : 0, sy: up ? 1.04 : i === 4 ? .92 : i === 5 ? .96 : 1, sx: i === 4 ? 1.04 : 1,
          tilt: up ? -6 : 8, brows: up || slam ? 'angry' : undefined, mouthShape: up ? 'grin' : slam ? 'o' : 'smile', mouth: slam ? 5 : 2.5,
          glint: i === 7 || i === 8,
          L: up ? AL(58, 112) : AL(80, 140, 62, 126), R: AR(x, y, x + 4, y + 26),
          back: table, over: '',
          top: mark + g(stamp, 'translate(0 0)') + (i === 4 ? impact(156, 136, 18) + text(60, 60, 'BAM!', { size: 18, rot: -10 }) : '') +
            (up ? motion(x, y - 34, 8, 'up') : '') + (i === 7 ? sparkle(186, 118, 5) + sparkle(130, 118, 3) : ''),
        };
      });
    },
  });

  // 9) requesting-changes — red marker circles a line, X's another, head shake with a frown.
  ZRO.define('requesting-changes', {
    label: 'Requesting changes', cat: 'work', fps: 8, still: 7,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const dx = -10, cx = 157, cy = 84;
      let d = rect(126, 36, 64, 100, { r: 3 });
      [52, 64, 84, 100, 116].forEach((y, i) => { d += path(`M134 ${y} h${[44, 36, 40, 30, 42][i]}`, { w: 3, stroke: '#777' }); });
      const prog = [0, .3, .6, .9, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1][f];
      let tip;
      if (f === 0) tip = [126, 72];
      else if (f <= 4) { const a = (190 + prog * 360) * Math.PI / 180; tip = [cx + Math.cos(a) * 28, cy + Math.sin(a) * 11]; }
      else if (f === 5) tip = [150, 108];
      else if (f === 6) tip = [170, 124];
      else if (f === 7) tip = [170, 108];
      else tip = [146, 132];
      const circ = prog ? path(pts(cx, cy, 28, 11, 190, 190 + prog * 360, 20), { stroke: RED, w: 3.5 }) : '';
      const x1 = f >= 6 ? path('M150 108 L170 124', { stroke: RED, w: 3.5 }) : '';
      const x2 = f >= 7 ? path('M170 108 L150 124', { stroke: RED, w: 3.5 }) : '';
      const shake = [0, 0, 0, 0, 0, 0, 0, 0, -8, 8, -8, 0][f];
      const hand = [tip[0] - dx + 12, tip[1] + 12];
      return {
        dx, tilt: f < 8 ? 6 : shake, hx: f < 8 ? 101 : 99, brows: f >= 4 ? 'angry' : undefined,
        mouthShape: f >= 8 ? 'frown' : 'flat', mouth: 2, mouthW: 4,
        L: f >= 8 ? AL(64, 136, 54, 120) : AL(80, 140, 62, 126), R: AR(hand[0], hand[1], hand[0] + 8, hand[1] + 26),
        top: d + circ + x1 + x2 + marker(tip[0], tip[1], 135) + (f >= 4 && f <= 5 ? text(186, 72, '!', { size: 18, fill: RED }) : '') +
          (f >= 8 ? text(56, 46, 'nope', { size: 14, rot: -8 }) + (f === 8 || f === 10 ? motion(70, 76, 8, 'left') : motion(124, 76, 8, 'right')) : ''),
      };
    }),
  });

  // 10) merging — two branch lines held wide, hands swing together, they fuse into one gold node.
  ZRO.define('merging', {
    label: 'Merging', cat: 'work', fps: 8, still: 5,
    frames: () => {
      const K = [[40, 104], [36, 100], [46, 108], [62, 114], [92, 122], [93, 121], [93, 121], [92, 122], [88, 124], [60, 114]];
      return K.map(([lx, ly], i) => {
        const rx = 198 - lx, merged = i >= 4 && i <= 8;
        const brL = path(`M8 60 Q${n((8 + lx) / 2)} ${n(60 - 6)} ${lx} ${ly}`, { stroke: BLUE, w: 5 }) + circle(18, 60, 5, { fill: BLUE, w: 2.2 }) + circle(n((8 + lx) / 2 + 4), n((60 + ly) / 2 - 2), 4.5, { fill: BLUE, w: 2.2 });
        const brR = path(`M192 60 Q${n((192 + rx) / 2)} ${n(60 - 6)} ${rx} ${ly}`, { stroke: GREEN, w: 5 }) + circle(182, 60, 5, { fill: GREEN, w: 2.2 }) + circle(n((192 + rx) / 2 - 4), n((60 + ly) / 2 - 2), 4.5, { fill: GREEN, w: 2.2 });
        const node = merged ? path(`M99 ${ly - 6} Q99 ${ly - 26} ${i === 4 ? 99 : 99} ${ly - 34}`, { stroke: GOLD, w: 7 }) + path(`M99 ${ly - 6} V${ly - 34}`, { stroke: INK, w: 1.5, op: 0 }) : '';
        const big = merged ? circle(99, ly - 2, i === 4 ? 13 : 10, { fill: GOLD, w: 3 }) + text(99, ly + 3, 'M', { size: i === 4 ? 14 : 11 }) : '';
        return {
          dy: i === 4 ? 3 : 0, sy: i === 4 ? .95 : i === 5 ? 1.02 : 1, tilt: i < 4 ? [0, -3, 2, 4][i] : 0,
          brows: i === 2 || i === 3 ? 'angry' : undefined, mouthShape: merged ? 'grin' : 'flat', mouth: 2.5, mouthW: 4, glint: i === 6,
          L: AL(lx, ly + (i === 4 ? 3 : 0), (78 + lx) / 2 - 6, 124), R: AR(rx, ly + (i === 4 ? 3 : 0), (120 + rx) / 2 + 6, 124),
          back: '', mid: '',
          top: brL + brR + node + big + (i === 3 ? motion(lx + 16, ly - 4, 8, 'left') + motion(rx - 16, ly - 4, 8, 'right') : '') +
            (i === 4 ? impact(99, ly - 2, 18) : '') + (i >= 5 && i <= 8 ? text(99, 24, 'MERGED', { size: 15, fill: GREEN }) + (i === 5 ? sparkle(150, 22, 5) + sparkle(48, 22, 4) : '') : ''),
        };
      });
    },
  });

  // 11) deploying — winds up, slaps a big red button, rocket shakes then lifts off in smoke; cheer.
  ZRO.define('deploying', {
    label: 'Deploying', cat: 'work', fps: 10, still: 6,
    frames: () => {
      const lifts = [0, 0, 0, 0, 6, 18, 38, 62, 90, 118, -1, -1, -1, 0];
      return lifts.map((L, i) => {
        const pressed = i === 2 || i === 3, rx = 160 + (i === 3 ? 2 : i === 4 ? -2 : 0);
        const ry = 176 - Math.max(0, L), gone = L < 0;
        const rocket = gone ? '' : `<g transform="translate(${rx} ${ry})${i === 13 ? ' scale(1.08 .9)' : ''}"><path d="M-9 0 L-9 -30 Q0 -48 9 -30 L9 0 Z" fill="${PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
          circle(0, -24, 4, { fill: SKY, w: 2.2 }) + `<path d="M-9 -8 L-16 2 L-9 0 Z M9 -8 L16 2 L9 0 Z" fill="${RED}" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/></g>`;
        const flame = !gone && L > 0 ? `<path d="M${rx - 6} ${ry + 1} Q${rx} ${ry + (i % 2 ? 22 : 16)} ${rx + 6} ${ry + 1} Z" fill="${GOLD}" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` : '';
        const smoke = (i >= 3 && i <= 12) ? [0, 1, 2].map((k) => puff(146 + k * 14, 182 - (k % 2) * 4, (i <= 9 ? 5 + Math.min(6, i - 3) : 10 - (i - 10) * 3) * (k === 1 ? 1.2 : 1), i >= 11 ? .6 : 1)).join('') : '';
        const pad = rect(142, 178, 36, 6, { r: 2, fill: '#999' });
        const btn = rect(26, 150, 30, 34, { r: 3, fill: '#ddd' }) + `<ellipse cx="41" cy="${pressed ? 150 : 147}" rx="11" ry="${pressed ? 3 : 5}" fill="${RED}" stroke="${INK}" stroke-width="2.6"/>`;
        const hand = [[46, 128], [44, 116], [42, 144], [42, 144], [56, 136], [62, 138], [66, 138], [70, 138], [72, 140], [74, 140], [52, 60], [56, 64], [64, 130], [70, 138]][i];
        const cheer = i === 10 || i === 11;
        return {
          dy: pressed ? 2 : 0, sy: i === 2 ? .95 : 1, tilt: i >= 7 && i <= 9 ? -10 : cheer ? -4 : 4, hx: i >= 5 && i <= 9 ? 102 : 99,
          brows: i <= 2 ? 'angry' : undefined, mouthShape: cheer ? 'grin' : i >= 4 ? 'o' : 'flat', mouth: cheer ? 3 : i >= 4 ? 4 : 2, glint: i === 9,
          L: AL(hand[0], hand[1]), R: cheer ? AR(146, 60) : AR(132, 146),
          back: pad + btn,
          top: rocket + flame + smoke + (i === 2 ? impact(41, 147, 13) : '') + (i === 1 ? motion(44, 98, 8, 'up') : '') +
            (L > 30 ? motion(rx, ry + 30, 10, 'down') : '') + (i === 3 ? path(`M150 150 l-4 2 M170 150 l4 2`, { w: 2 }) : '') +
            (gone ? star(160, 18 + (i - 10) * 2, 7 - (i - 10)) + sparkle(178, 30, 4) : '') + (i === 13 ? motion(160, 120, 8, 'down') : ''),
        };
      });
    },
  });

  // 12) shipping — tapes the box shut (RRIP), slaps a label, kicks it out of frame, waves.
  ZRO.define('shipping', {
    label: 'Shipping', cat: 'work', fps: 8, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const bx = f === 6 ? 138 : f === 7 ? 146 : 128, gone = f >= 8 && f <= 10, drop = f === 11;
      const by = drop ? 134 : 140, bh = drop ? 40 : 44;
      const taped = f >= 1 ? Math.min(46, [0, 14, 28, 46][Math.min(3, f)]) : 0;
      const box = gone ? '' : rect(bx, by, 48, bh, { r: 2, fill: '#d9a066' }) + path(`M${bx} ${by} l-6 -8 M${bx + 48} ${by} l6 -8`, { w: 3 }) +
        (taped ? rect(bx + 1, by - 2, taped, 5, { r: 1, fill: '#e8d9a8', w: 2 }) : '') +
        (f >= 4 ? g(rect(-14, -7, 28, 14, { r: 2, w: 2.2 }) + text(0, 4, 'SHIP', { size: 9 }), `translate(${bx + 24} ${by + 22}) scale(${f === 4 ? 1.3 : 1})`) : '');
      const tape = f <= 3 ? [bx + 4 + taped, by - 8] : null;
      let R = AR(132, 146), F = [[84, 180], [114, 180]], rot = 0, extra = {};
      if (tape) R = AR(tape[0], tape[1] - 4, 136, 112);
      if (f === 5) { F = [[84, 180], [100, 168]]; rot = -3; extra = { brows: 'angry', mouthShape: 'grin', mouth: 2 }; }
      if (f === 6) { F = [[84, 180], [134, 166]]; rot = 3; extra = { mouth: 5 }; }
      if (f === 7) { F = [[84, 180], [124, 172]]; rot = 1; }
      if (f === 9 || f === 10) { R = AR(f === 9 ? 150 : 158, 66, 146, 96); extra = { mouthShape: 'smile', mouth: 3, tilt: -4 }; }
      return {
        F, rot, tilt: f <= 4 ? 8 : 0, mouthShape: 'flat', mouth: 2, mouthW: 4, ...extra, glint: f === 10,
        L: AL(80, 140, 62, 126), R,
        back: box,
        top: (tape ? `<path d="M${tape[0] - 6} ${tape[1] - 12} h12 v8 l-4 6 h-8 z" fill="${RED}" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>` + circle(tape[0], tape[1] - 8, 3, { fill: '#e8d9a8', w: 1.8 }) : '') +
          (f === 3 ? text(170, 116, 'RRIP', { size: 13, rot: -8 }) : '') + (f === 6 ? impact(136, 168, 10) : '') +
          (f === 6 || f === 7 ? motion(bx - 4, 162, 10, 'left') : '') +
          (f === 8 ? motion(186, 160, 12, 'right') + puff(176, 182, 6) + puff(188, 178, 4) : '') +
          (f === 9 || f === 10 ? text(176, 140, 'bye', { size: 13, op: f === 9 ? 1 : .6 }) : '') + (drop ? motion(152, 122, 8, 'down') : ''),
      };
    }),
  });

  // 13) syncing — spins a sync icon on one finger like a basketball, flicks it to keep it going.
  ZRO.define('syncing', {
    label: 'Syncing', cat: 'work', fps: 10, still: 1,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const flick = f === 0 || f === 4, hx = flick ? 150 : 146, hy = flick ? 94 : 88, cy = 50 + (flick ? 2 : 0), cx = 146, rot = f * 45;
      const arcs = g(path(pts(0, 0, 20, 20, 20, 160, 10), { stroke: BLUE, w: 6 }) + path(pts(0, 0, 20, 20, 200, 340, 10), { stroke: BLUE, w: 6 }) +
        `<polygon points="-27,-4 -13,-4 -20,6" transform="rotate(160 0 0) translate(0 0)" fill="${BLUE}" stroke="${INK}" stroke-width="1.8"/>` +
        `<polygon points="-27,-4 -13,-4 -20,6" transform="rotate(340 0 0)" fill="${BLUE}" stroke="${INK}" stroke-width="1.8"/>`, `translate(${cx} ${cy}) rotate(${rot})`);
      return {
        dy: f % 2, tilt: -6, hx: 101, mouthShape: 'smile', mouth: 2.5, glint: f === 2 || f === 6,
        L: AL(80, 138, 56, 120), R: AR(hx, hy, 150, 108),
        over: path(`M${hx} ${hy - 5 + (f % 2)} V${cy + 24}`, { w: 5 }) + path(`M${hx} ${hy - 5 + (f % 2)} V${cy + 24}`, { w: 2, stroke: PAPER }),
        top: circle(cx, cy, 13, { fill: '#e8f3ff', w: 0 }) + arcs + path(pts(cx, cy, 30, 9, 200 + f * 10, 300 + f * 10, 8), { w: 2, op: .7 }) +
          (flick ? motion(hx - 12, hy - 6, 7, 'left') + text(178, 96, 'flick', { size: 10 }) : '') + (f === 2 ? sparkle(178, 30, 4) : ''),
      };
    }),
  });

  // 14) uploading — crouch, heave a file overhead into the cloud; cloud gulps, shows a check.
  ZRO.define('uploading', {
    label: 'Uploading', cat: 'work', fps: 8, still: 5,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const cs = f === 4 ? [1.12, .82] : f === 5 ? [.96, 1.1] : [1, 1];
      const files = [[99, 122, 1], [99, 128, 1], [99, 46, 1], [130, 28, .8], [150, 34, .4], null, null, null, null, [99, 122, .6]];
      const file = files[f] ? g(doc(-11, -14, 22, 28, 3), `translate(${files[f][0]} ${files[f][1]}) scale(${files[f][2]})`) : '';
      const up = f === 2, crouch = f === 1;
      return {
        dy: crouch ? 4 : 0, sy: crouch ? .94 : up ? 1.05 : 1, lift: up ? 5 : 0, tilt: f >= 2 && f <= 5 ? -8 : 2, hx: f >= 3 && f <= 6 ? 101 : 99,
        brows: crouch ? 'angry' : undefined, mouthShape: f >= 6 ? 'smile' : crouch ? 'flat' : 'o', mouth: up ? 5 : 2.5, glint: f === 7,
        L: up ? AL(88, 58, 70, 80) : f >= 3 && f <= 7 ? AL(70, 138, 58, 124) : AL(88, 124 + (crouch ? 2 : 0), 70, 130),
        R: up ? AR(110, 58, 128, 80) : f >= 3 && f <= 7 ? AR(f === 7 ? 146 : 128, f === 7 ? 96 : 138, 140, 120) : AR(110, 124 + (crouch ? 2 : 0), 128, 130),
        over: f === 7 ? path('M146 90 v-10', { w: 5 }) + path('M146 90 v-10', { w: 2, stroke: PAPER }) : '',
        top: cloud(152, 30, cs[0], cs[1]) + (f >= 5 && f <= 7 ? okc(152, 30, f === 5 ? 11 : 8) : arrow(152, 30 - (f % 2) * 3, .9, 0, BLUE)) + file +
          (f === 3 ? motion(118, 40, 9, 'down') : '') + (f === 2 ? motion(99, 76, 8, 'down') : '') +
          (f === 1 ? path('M70 166 l-6 2 M128 166 l6 2', { w: 2 }) : '') + (f === 6 ? sparkle(186, 16, 4) : '') + (f === 9 ? sparkle(116, 110, 3) : ''),
      };
    }),
  });

  // 15) downloading — cloud on the left bulges, a file drops; Zro catches it (squash) and hugs it.
  ZRO.define('downloading', {
    label: 'Downloading', cat: 'work', fps: 8, still: 6,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const cs = f === 1 ? [1.08, 1.12] : f === 2 ? [1.02, .88] : [1, 1];
      const files = [null, null, [50, 58, .7], [70, 82, .9], [86, 100, 1], [99, 122, 1], [99, 120, 1], [99, 120, 1], [99, 122, 1], null];
      const file = files[f] ? g(doc(-11, -14, 22, 28, 3, { rot: f === 3 ? -14 : f === 4 ? -6 : 0 }), `translate(${files[f][0]} ${files[f][1]}) scale(${files[f][2]})`) : '';
      const catchF = f === 5, ready = f >= 2 && f <= 4;
      return {
        hx: 97, dy: catchF ? 4 : f === 6 ? -1 : 0, sy: catchF ? .93 : 1, tilt: f <= 3 ? -6 : 4,
        brows: f === 3 ? 'up' : undefined, mouthShape: f >= 6 ? 'smile' : f === 4 ? 'o' : 'flat', mouth: f >= 6 ? 3 : 3, glint: f === 7,
        L: ready ? AL(78, 96, 58, 110) : f >= 5 && f <= 8 ? AL(88, 126, 68, 132) : AL(70, 138, 58, 124),
        R: ready ? AR(110, 98, 140, 110) : f >= 5 && f <= 8 ? AR(110, 126, 130, 132) : AR(128, 138, 140, 120),
        over: f >= 5 && f <= 8 ? file : '',
        top: cloud(48, 30, cs[0], cs[1]) + (f <= 1 ? arrow(48, 30 + f * 4, .9, 180, GREEN) : '') + (f >= 5 && f <= 8 ? '' : file) +
          (f === 3 || f === 4 ? motion(files[f][0] - 6, files[f][1] - 20, 9, 'up') : '') + (catchF ? impact(99, 122, 22) : '') +
          (f === 6 ? okc(122, 104, 10) : f === 7 || f === 8 ? okc(122, 104, 8) : '') + (f === 7 ? sparkle(140, 84, 4) : '') +
          (f === 9 ? sparkle(100, 118, 4) + sparkle(112, 106, 3) : ''),
      };
    }),
  });

  // 16) scanning — holds up a page; a red laser from his shades sweeps it top to bottom; beep, check.
  ZRO.define('scanning', {
    label: 'Scanning', cat: 'work', fps: 9, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const ly = [0, 66, 76, 86, 96, 106, 116, 126, 0, 0][f], hx = 94, hy = 76;
      const scanned = f >= 8 ? 72 : ly ? ly - 58 : 0;
      const page = rect(14, 58, 50, 72, { r: 2 }) + (scanned ? rect(15.5, 59.5, 47, Math.min(69, scanned), { r: 1, w: 0, fill: '#c9f2d8' }) : '') +
        [0, 1, 2, 3, 4, 5].map((i) => path(`M20 ${70 + i * 10} h${i % 2 ? 26 : 36}`, { w: 2.4, stroke: '#777' })).join('');
      const beam = ly ? `<path d="M${hx - 14} ${hy - 2} L64 ${ly - 2} L64 ${ly + 2} Z" fill="${RED}" opacity=".35"/>` + path(`M14 ${ly} H64`, { stroke: RED, w: 3 }) + circle(hx - 14, hy - 2, 2.5, { fill: RED, w: 0 }) : '';
      return {
        hx, hy, tilt: f >= 8 ? 2 : -6, mouthShape: f >= 8 ? 'smile' : 'flat', mouth: 2.5, mouthW: 3, glint: f === 0 || f === 9,
        L: AL(f === 8 ? 58 : 60, f === 8 ? 116 : 120, 70, 128), R: AR(132, 146),
        top: page + beam + (f >= 8 ? okc(39, 94, f === 8 ? 14 : 11) : '') + (f === 8 ? text(39, 50, 'BEEP', { size: 13 }) : '') + (f === 9 ? sparkle(70, 56, 4) : ''),
      };
    }),
  });

  // 17) crunching-numbers — pecks a calculator; digits fly out; steam; result 42.
  ZRO.define('crunching-numbers', {
    label: 'Crunching numbers', cat: 'work', fps: 10, still: 8,
    frames: () => {
      const glyphs = ['7', '3', '+', '9', '%', '1', '5', 'x'];
      return [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
        const done = f >= 8, keyAt = [[86, 130], [98, 136], [92, 124], [100, 130], [86, 136], [94, 130], [100, 124], [88, 124]][f % 8];
        const pressed = !done && f % 2 === 0;
        const calc = rect(74, 104, 36, 46, { r: 5, fill: '#444' }) + rect(78, 108, 28, 11, { r: 2, fill: '#cfe8c8', w: 2 }) +
          text(104, 117, done ? '42' : glyphs[f % 8], { size: 10, anchor: 'end', mono: 1 }) +
          [0, 1, 2].map((r) => [0, 1, 2].map((c) => rect(79 + c * 9, 123 + r * 7.5, 7, 5.5, { r: 1.2, w: 1.2, fill: done && r === 2 && c === 2 ? GOLD : PAPER })).join('')).join('');
        let fly = '';
        if (!done) for (let k = 0; k < 3; k++) {
          const age = (f - k * 2 + 16) % 6, s = (k + Math.floor(f / 2)) % 8, side = k % 2 ? 1 : -1;
          fly += text(92 + side * (10 + age * 11), 100 - age * 12, glyphs[s], { size: 16 - age, mono: 1, op: 1 - age / 7, rot: side * age * 10 });
        }
        const hand = done ? [124, 126] : [keyAt[0] + 4, keyAt[1] + (pressed ? 4 : -4)];
        return {
          hx: 98, hy: 79, tilt: done ? -4 : 7, dy: pressed ? 1 : 0, brows: done ? 'up' : 'angry',
          mouthShape: done ? 'grin' : 'flat', mouth: 2.5, mouthW: done ? 5 : 3, glint: f === 9,
          L: AL(76, 144, 60, 130), R: AR(hand[0], hand[1], 136, 130),
          mid: calc,
          top: fly + (!done && f >= 4 ? path(`M${92 + (f % 2) * 4} 54 q-4 -5 0 -10 q4 -5 0 -10 M${108 - (f % 2) * 4} 52 q4 -5 0 -10`, { w: 2.2, stroke: '#888' }) : '') +
            (pressed ? sticks(hand[0] - 6, hand[1] - 9, 1) : '') +
            (done ? text(150, 64, '= 42', { size: f === 8 ? 22 : 18 }) + sparkle(178, 48, 5) + (f === 8 ? sparkle(124, 46, 3) : '') : ''),
        };
      });
    },
  });

  // 18) writing-notes — notepad + pencil; scribble lines appear one by one; underline flourish + star.
  ZRO.define('writing-notes', {
    label: 'Writing notes', cat: 'work', fps: 8, still: 9,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const rows = [118, 126, 134, 142], prog = [[0], [12], [24], [24, 10], [24, 22], [24, 22, 8], [24, 22, 20], [24, 22, 20, 10], [24, 22, 20, 18], [24, 22, 20, 18], [24, 22, 20, 18], [24, 22, 20, 18]][f];
      const done = f >= 9;
      const pad = rect(76, 106, 40, 44, { r: 3 }) + [80, 88, 96, 104, 112].map((x) => circle(x, 106, 2.4, { fill: '#999', w: 1.6 })).join('') +
        prog.map((len, i) => len ? wavy(81, rows[i], len) : '').join('') +
        (done ? path('M81 147 Q96 150 110 146', { stroke: RED, w: 2.4 }) : '') + (f >= 10 ? star(108, 118, f === 10 ? 6.5 : 5.5) : '');
      const li = prog.length - 1, endX = 81 + (prog[li] || 0);
      const tip = done ? [112, f === 9 ? 146 : 132] : [endX, rows[li] - (f % 2 ? 1 : 3)];
      return {
        hx: 97, hy: 80, tilt: done ? 0 : 8, dy: f % 2, mouthShape: done ? 'smile' : 'tongue', mouth: 2, mouthW: 3, mouthX: 7, glint: f === 11,
        L: AL(78, 146, 62, 132), R: AR(tip[0] + 9, tip[1] - 12, 140, 128),
        mid: pad, over: pencil(tip[0], tip[1], -60, 26, GOLD),
        top: (!done && f % 2 === 0 ? path(`M${tip[0] + 18} ${tip[1] - 28} l4 -3 M${tip[0] + 20} ${tip[1] - 22} l5 0`, { w: 2 }) : '') +
          (f === 11 ? sparkle(126, 112, 4) : '') + (done && f !== 11 ? text(150, 64, 'noted', { size: 12 }) : ''),
      };
    }),
  });

  // 19) whiteboard — draws axes and three bars, slashes a trend arrow up, turns and taps it.
  ZRO.define('whiteboard', {
    label: 'Whiteboard', cat: 'work', fps: 7, still: 9,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const dx = 14;
      const bars = [[22, 22], [38, 36], [54, 52]];
      let board = rect(8, 30, 70, 86, { r: 3 }) + path('M20 116 l-6 68 M66 116 l6 68', { w: 3.5 }) + path('M17 40 V104 H72', { w: 2.6 });
      bars.forEach(([x, hgt], i) => {
        const st = 1 + i * 2, k = f < st ? 0 : f === st ? .5 : 1;
        if (k) board += rect(x, 104 - hgt * k, 11, hgt * k, { r: 1, fill: [SKY, GOLD, GREEN][i], w: 2.2 });
      });
      if (f >= 7) board += path(`M20 92 L40 78 L${f === 7 ? 54 : 66} ${f === 7 ? 66 : 46}`, { stroke: RED, w: 3 });
      if (f >= 8) board += `<polygon points="70,40 58,44 66,52" fill="${RED}" stroke="${INK}" stroke-width="1.6"/>`;
      const draw = [[20, 104], [28, 92], [28, 82], [44, 80], [44, 68], [60, 68], [60, 52], [54, 66], [66, 46], [60, 56], [60, 52], [64, 64]][f];
      const turned = f >= 9;
      const hand = [draw[0] - dx + 6, draw[1] + 6];
      return {
        dx, rot: turned ? -1 : -3, hx: turned ? 99 : 95, tilt: turned ? 4 : -10, dy: f % 2 && !turned ? 1 : 0,
        mouthShape: turned ? 'grin' : 'flat', mouth: 2.5, mouthW: 3, mouthX: turned ? 5 : 1, brows: f === 8 ? 'up' : undefined, glint: f === 11,
        L: AL(hand[0], hand[1], 60, (102 + hand[1]) / 2 + 12), R: turned ? AR(132, 118, 146, 108) : AR(132, 146),
        top: board + marker(draw[0], draw[1], 135, BLUE) + (f === 10 ? impact(60, 52, 9) : '') + (f === 9 ? text(150, 62, 'see?', { size: 13 }) : '') +
          (turned ? '' : path(`M${draw[0] + 14} ${draw[1] - 6} l4 -4`, { w: 2, op: f % 2 ? 1 : 0 })) + (f === 11 ? sparkle(136, 64, 4) : ''),
      };
    }),
  });

  // 20) scheduling — flips wall-calendar pages (12→13→14→15), then circles the date in red.
  ZRO.define('scheduling', {
    label: 'Scheduling', cat: 'work', fps: 8, still: 9,
    frames: () => {
      const days = ['12', '13', '14', '15'];
      return [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
        const st = f <= 6 ? Math.floor(f / 2) : 3, lifting = f <= 5 && f % 2 === 1, flown = f >= 2 && f <= 6 && f % 2 === 0;
        const cur = lifting ? days[st] : days[st];
        const under = lifting ? days[st + 1] : null;
        let cal = rect(128, 24, 58, 78, { r: 4 }) + rect(128, 24, 58, 16, { r: 4, fill: RED }) + circle(142, 24, 3, { fill: '#aaa', w: 2 }) + circle(172, 24, 3, { fill: '#aaa', w: 2 }) +
          text(157, 36, 'DUE', { size: 10, fill: '#fff' });
        if (lifting) {
          cal += text(157, 88, under, { size: 30 }) +
            `<path d="M129.5 40 H184.5 V66 Q157 74 129.5 66 Z" fill="${PAPER}" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>` +
            `<path d="M129.5 66 Q157 58 184.5 66 Q157 74 129.5 66 Z" fill="#e6dcc5" stroke="${INK}" stroke-width="2.2"/>` + g(text(0, 0, cur, { size: 30 }), 'translate(157 62) scale(1 .4)');
        } else cal += text(157, 84, cur, { size: 30 });
        const fly = flown ? g(rect(-14, -6, 28, 12, { r: 2, w: 2.2 }), `translate(${150 + (f % 4) * 4} 12) rotate(${f % 4 ? 18 : -14})`) + motion(124, 12, 8, 'left') : '';
        const circ = f >= 8 ? path(pts(157, 74, 20, 17, 200, f === 8 ? 380 : 575, 22), { stroke: RED, w: 3.5 }) : '';
        let R;
        if (lifting) R = AR(158, 74, 150, 104);
        else if (f <= 6) R = AR(152, 104, 146, 118);
        else if (f === 7) R = AR(150, 102, 144, 116);
        else if (f <= 9) R = AR(f === 8 ? 140 : 170, f === 8 ? 80 : 70, 150, 104);
        else R = AR(132, 146);
        const pen = f >= 7 && f <= 9 ? marker(R[2][0] - 8, R[2][1] - 10, 135, RED) : '';
        return {
          tilt: f >= 10 ? (f === 10 ? 6 : -2) : -6, hx: 102, dy: lifting ? -1 : 0, mouthShape: f >= 10 ? 'smile' : 'flat', mouth: 2.5, mouthW: 3, glint: f === 11,
          L: AL(80, 140, 58, 124), R,
          top: cal + fly + circ + pen + (f === 9 ? sparkle(186, 54, 4) : '') + (f >= 10 ? text(56, 58, 'booked', { size: 12, rot: -6 }) : ''),
        };
      });
    },
  });

  // 21) emailing — folds a letter, seals it with a heart, tosses it; it sprouts wings and flies off.
  ZRO.define('emailing', {
    label: 'Emailing', cat: 'work', fps: 8, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const env = (x, y, s, flap, wings, seal) => g(
        (wings ? `<path d="M-14 -4 Q-30 ${wings > 0 ? -22 : 6} -38 ${wings > 0 ? -14 : 4} Q-28 -2 -14 2 Z M14 -4 Q30 ${wings > 0 ? -22 : 6} 38 ${wings > 0 ? -14 : 4} Q28 -2 14 2 Z" fill="${PAPER}" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>` : '') +
        rect(-18, -12, 36, 24, { r: 2, fill: PAPER, w: 3 }) +
        (flap === 'open' ? `<path d="M-18 -12 L0 -26 L18 -12" fill="${PAPER}" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>` : path('M-18 -12 L0 2 L18 -12', { w: 2.6 })) +
        (seal ? `<path transform="translate(0 -2) scale(${seal})" d="M0 4 C-2 -2 -10 -1 -9 5 C-8 10 -2 13 0 16 C2 13 8 10 9 5 C10 -1 2 -2 0 4Z" fill="${RED}" stroke="${INK}" stroke-width="2" stroke-linejoin="round" />` : ''),
        `translate(${x} ${y}) scale(${s})`);
      let prop = '', top = '', L = AL(84, 124, 66, 130), R = AR(114, 124, 132, 130), extra = {};
      if (f === 0) prop = rect(84, 96, 30, 40, { r: 2 }) + [0, 1, 2, 3].map((i) => path(`M89 ${106 + i * 7} h${i % 2 ? 14 : 20}`, { w: 2, stroke: '#777' })).join('');
      if (f === 1) prop = rect(84, 110, 30, 26, { r: 2 }) + rect(84, 110, 30, 10, { r: 2, fill: '#eee' }) + path('M89 126 h20', { w: 2, stroke: '#777' });
      if (f === 2) prop = rect(84, 116, 30, 18, { r: 2, fill: '#eee' });
      if (f === 3) prop = env(99, 124, .9, 'open', 0, 0);
      if (f === 4) prop = env(99, 124, .9, 'closed', 0, .62);
      if (f === 5) { prop = env(99, 124, .9, 'closed', 0, .5); extra = { mouth: 3, mouthW: 3, blush: true, tilt: 4 }; top = sparkle(126, 108, 4); }
      if (f === 6) { prop = env(99, 132, .9, 'closed', 0, .5); L = AL(86, 132, 66, 136); R = AR(112, 132, 132, 136); extra = { dy: 4, sy: .95, brows: 'angry' }; }
      if (f === 7) { top = env(146, 60, .8, 'closed', 1, .5) + motion(124, 74, 8, 'left'); L = AL(70, 138, 58, 124); R = AR(142, 78, 150, 100); extra = { lift: 3, sy: 1.04, tilt: -8, mouth: 5 }; }
      if (f === 8) { top = env(166, 38, .7, 'closed', -1, .5) + motion(146, 52, 9, 'left'); R = AR(146, 92, 150, 110); L = AL(70, 138, 58, 124); extra = { tilt: -10 }; }
      if (f === 9) { top = env(182, 18, .5, 'closed', 1, .5) + motion(166, 28, 10, 'left') + text(150, 44, 'whoosh', { size: 11, rot: -20 }); R = AR(132, 146); L = AL(70, 138, 58, 124); extra = { tilt: -10, mouthShape: 'smile' }; }
      if (f === 10 || f === 11) { top = sparkle(184, 14, f === 10 ? 5 : 3) + text(160, 64, 'SENT', { size: 14, op: f === 10 ? 1 : .6 }); R = AR(f === 10 ? 150 : 156, 60, 146, 96); L = AL(70, 138, 58, 124); extra = { mouthShape: 'smile', mouth: 3, glint: f === 10, tilt: -2 }; }
      return { tilt: f <= 5 ? 6 : 0, mouthShape: 'flat', mouth: 2, mouthW: 4, ...extra, L, R, mid: prop, top };
    }),
  });

  // 22) phone-call — phone buzzes in hand, up to the ear, chats, laughs, nods, "OK!".
  ZRO.define('phone-call', {
    label: 'Phone call', cat: 'work', fps: 7, still: 5,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const ear = f >= 2 && f <= 8;
      const handP = f === 0 ? [140, 132] : f === 1 ? [142, 120] : f === 9 ? [138, 116] : [120, 86];
      const phone = (x, y, rot) => g(rect(-6, -13, 12, 26, { r: 3, fill: INK, w: 2 }) + rect(-4, -10, 8, 18, { r: 1.5, fill: SKY, w: 0 }), `translate(${x} ${y}) rotate(${rot})`);
      const ph = ear ? phone(handP[0] - 2, handP[1] - 8, 12) : phone(handP[0] + (f === 0 ? 2 : -2), handP[1] - 12, f === 0 ? 8 : -8);
      const talkL = [null, null, [64, 118], [58, 112], [66, 128], [82, 134], [80, 136], [70, 138], [56, 110], [70, 138]][f];
      const tilts = [0, 4, 10, -2, 2, -6, -8, 6, 0, 2];
      return {
        tilt: tilts[f], hx: ear ? 97 : 99, dy: f === 5 || f === 6 ? 1 : 0, shades: f === 1 ? 'low' : 'on', eyes: 'wide', brows: f === 1 ? 'up' : undefined,
        mouthShape: f === 5 || f === 6 ? 'grin' : f === 7 ? 'flat' : f >= 8 ? 'smile' : 'o', mouth: [2, 3, 3, 5, 2, 4, 3, 2, 3, 2.5][f], mouthX: ear ? 3 : 5,
        L: talkL ? AL(talkL[0], talkL[1]) : AL(70, 138, 58, 124), R: AR(handP[0], handP[1], ear ? 148 : 140, ear ? 104 : (102 + handP[1]) / 2 + 10),
        over: ph,
        top: (f <= 1 ? path(`M${handP[0] + 12} ${handP[1] - 22} l6 -3 M${handP[0] + 14} ${handP[1] - 12} l7 0 M${handP[0] - 10} ${handP[1] - 22} l-6 -3`, { w: 2.2 }) + text(166, 98, 'bzz', { size: 12, rot: f ? 8 : -8 }) : '') +
          (f === 3 ? bubble(18, 40, 48, 24, 70, 74) + text(42, 57, 'yo!', { size: 14 }) : '') +
          (f === 4 ? bubble(18, 40, 48, 24, 70, 74) + text(42, 57, '...', { size: 14 }) : '') +
          (f === 5 || f === 6 ? text(44, 58 + (f - 5) * 4, 'HA', { size: 18 - (f - 5) * 2, rot: -10 }) + text(52, 76, 'ha', { size: 12, rot: 8 }) : '') +
          (f === 7 ? text(46, 62, 'mm', { size: 13 }) : '') + (f === 8 ? bubble(14, 38, 50, 26, 70, 74) + text(39, 57, 'OK!', { size: 15 }) : ''),
      };
    }),
  });

  // 23) headset-meeting — headset on, three video tiles take turns talking; Zro nods, then pitches in.
  ZRO.define('headset-meeting', {
    label: 'Headset meeting', cat: 'work', fps: 6, still: 7,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const speaker = f <= 2 ? 0 : f <= 5 ? 2 : 3;
      const tiles = [['A', 14, '#62d6ff'], ['B', 78, '#ff5fa2'], ['C', 142, '#2fbf71']].map(([L, x, dot], i) => {
        const on = i === speaker, bars = on ? [0, 1, 2].map((b) => rect(x + 30 + b * 5, 34 - (2 + ((f + b) % 3) * 3), 3, 2 + ((f + b) % 3) * 3, { r: 1, w: 0, fill: GREEN })).join('') : '';
        return rect(x, 6, 44, 32, { r: 6, fill: '#2a2a2a', stroke: on ? GREEN : INK, w: on ? 3.5 : 2.5 }) + ZRO.h.agent(x + 8, 11, L, dot, 20) + bars;
      }).join('');
      const zTalk = speaker === 3;
      const nod = zTalk ? 0 : f % 2 ? 6 : -1;
      const hx = 99, hy = 76 + (zTalk ? 0 : f % 2 ? 1 : 0);
      const headset = path(`M${hx - 18} ${hy + 2} Q${hx - 20} ${hy - 24} ${hx} ${hy - 24} Q${hx + 20} ${hy - 24} ${hx + 18} ${hy + 2}`, { w: 4.5 }) +
        rect(hx - 23, hy - 6, 9, 15, { r: 4, fill: INK, w: 2 }) + rect(hx + 14, hy - 6, 9, 15, { r: 4, fill: INK, w: 2 }) +
        path(`M${hx - 18} ${hy + 8} Q${hx - 14} ${hy + 18} ${hx - 1} ${hy + 11}`, { w: 3 }) + circle(hx - 1, hy + 11, 3, { fill: INK, w: 1 });
      return {
        hy: 76 + (zTalk ? 0 : f % 2 ? 1 : 0), tilt: nod, mouthShape: zTalk ? (f % 2 ? 'o' : 'smile') : 'flat', mouth: zTalk ? 5 : 2.5, mouthW: zTalk ? 4 : 3, mouthX: 7,
        head: headset, glint: f === 9,
        L: zTalk ? AL(f === 7 ? 50 : 56, f === 7 ? 108 : 116) : AL(80, 140, 58, 124), R: f === 9 ? AR(148, 98, 146, 120) : AR(132, 146),
        over: f === 9 ? path('M148 92 v-10', { w: 5 }) + path('M148 92 v-10', { w: 2, stroke: PAPER }) : '',
        top: tiles + (zTalk ? path(`M128 ${84 + (f % 2) * 2} l8 -3 M129 ${92 + (f % 2) * 2} l9 0`, { w: 2.2 }) : '') +
          (!zTalk && f % 2 ? text(150, 76, 'mhm', { size: 11 }) : ''),
      };
    }),
  });

  // 24) waiting — checks the wristwatch, taps it, foot taps, sighs.
  ZRO.define('waiting', {
    label: 'Waiting', cat: 'work', fps: 6, still: 2,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((f) => {
      const tap = f % 2 === 1 && f < 8, sigh = f === 8 || f === 9;
      const wx = 98, wy = 116;
      const watch = rect(wx - 3, wy - 9, 6, 18, { r: 2, fill: INK, w: 1.5 }) + circle(wx, wy, 7, { fill: '#fff', w: 2.6 }) +
        path(`M${wx} ${wy} L${n(wx + Math.cos((f * 30 - 90) * Math.PI / 180) * 5)} ${n(wy + Math.sin((f * 30 - 90) * Math.PI / 180) * 5)}`, { w: 1.6, stroke: RED });
      const foot = f % 2 === 0 ? [[84, 180], [118, 172]] : [[84, 180], [116, 180]];
      return {
        F: sigh ? [[84, 180], [114, 180]] : foot, dy: sigh ? 2 : 0, tilt: sigh ? -4 : 8, hx: sigh ? 99 : 97, hy: sigh ? 76 : 78,
        shades: f >= 4 && f <= 7 ? 'low' : 'on', eyes: 'open', brows: f >= 4 ? 'sad' : 'angry',
        mouthShape: sigh ? 'o' : 'flat', mouth: sigh ? 3 : 2, mouthW: 3,
        L: AL(106, 116, 78, 132), R: sigh ? AR(132, 146) : AR(tap ? 104 : 112, tap ? 108 : 98, 140, 112),
        over: watch,
        top: (tap ? sticks(100, 98, 1) + text(140, 82, 'tap', { size: 11 }) : '') + (f % 2 === 0 && !sigh ? path('M124 166 l5 -3 M126 172 l6 0', { w: 2 }) : '') +
          (sigh ? path(`M${117 + (f - 8) * 6} ${86} q6 -2 8 2 q4 -4 8 0 q4 4 0 7 q-5 4 -10 0 q-6 2 -6 -9z`, { fill: '#eee', w: 2 }) + text(156, 72, 'sigh', { size: 11 }) : '') +
          (f === 10 || f === 11 ? text(150, 64, 'tick', { size: 11, op: f === 10 ? 1 : .6 }) : ''),
      };
    }),
  });

  // 25) queued — leans on a giant hourglass, bored (zzz), sand runs out, flips it with a spin.
  ZRO.define('queued', {
    label: 'Queued', cat: 'work', fps: 6, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].map((f) => {
      const cx = 158, cy = 140, k = Math.min(1, f / 9);
      const rot = f === 10 ? 70 : f === 11 ? 150 : f === 12 ? 190 : 0;
      const sandTop = f >= 12 ? 1 : f >= 10 ? 0 : 1 - k, sandBot = f >= 12 ? 0 : f >= 10 ? 1 : k;
      // glass: top bulb from y-30 to y, bottom bulb y to y+30 (local coords)
      const tTop = -4 - 22 * sandTop, bTop = 26 - 22 * sandBot;
      const sand = (sandTop > .02 ? `<path d="M${n(-16 * (-tTop / 30))} ${n(tTop)} L${n(16 * (-tTop / 30))} ${n(tTop)} L2 -3 L-2 -3 Z" fill="${GOLD}"/>` : '') +
        (sandBot > .02 ? `<path d="M-15 27 L15 27 L${n(5 * sandBot)} ${n(bTop)} L${n(-5 * sandBot)} ${n(bTop)} Z" fill="${GOLD}"/>` : '') +
        (f < 10 && sandTop > .02 ? path(`M0 -2 V${n(bTop)}`, { stroke: GOLD, w: 2 }) : '');
      const glass = rect(-22, -36, 44, 6, { r: 2, fill: '#c98b4a', w: 2.6 }) + rect(-22, 30, 44, 6, { r: 2, fill: '#c98b4a', w: 2.6 }) +
        `<path d="M-17 -30 Q-17 -10 -2 0 Q-17 10 -17 30 L17 30 Q17 10 2 0 Q17 -10 17 -30 Z" fill="#eef8ff" stroke="${INK}" stroke-width="2.8" stroke-linejoin="round"/>` + sand;
      const hg = g(glass, `translate(${cx} ${cy}) rotate(${rot})`);
      const flipping = f >= 10 && f <= 12;
      const bored = f >= 3 && f <= 8;
      let R = AR(136, 104, 140, 122);
      if (flipping) R = AR([140, 152, 140][f - 10], [106, 92, 108][f - 10], 146, 120);
      return {
        rot: flipping ? 0 : 3, tilt: bored ? 12 : f === 13 ? -4 : 6, hx: 101, dy: f === 13 ? -1 : 0, lift: f === 12 ? 2 : 0,
        shades: bored ? 'low' : 'on', eyes: 'closed', mouthShape: f === 13 ? 'smile' : 'flat', mouth: 2, mouthW: 3, brows: f === 9 ? 'up' : undefined,
        L: AL(84, 138, 62, 128), R,
        F: bored ? [[84, 180], [118, 180]] : [[84, 180], [114, 180]],
        top: hg + (bored ? ZRO.h.zzz(112, 52, f) : '') + (f === 9 ? text(126, 50, '!', { size: 20 }) : '') +
          (flipping ? path(pts(cx, cy, 34, 34, 200 + (f - 10) * 40, 280 + (f - 10) * 40, 8), { w: 2.4 }) : '') +
          (f === 13 ? text(60, 52, 'next!', { size: 13, rot: -8 }) + sparkle(186, 96, 4) : '') +
          (f <= 2 ? text(56, 50, 'queued', { size: 11, op: .8 }) : ''),
      };
    }),
  });
})();
