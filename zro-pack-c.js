// PACK C — "react": emotions & reactions. 25 frame-by-frame Zro animations (no tweening).
// Stage 200x200. Head (99,76) r17, shoulders (78,102)/(120,102), feet on y≈184. Shades on by default.
(() => {
  const { INK, PAPER, GOLD, RED, BLUE, GREEN, PINK, SKY, n, path, circle, rect, text, sparkle, star, heart, motion, tube, sweat, hand } = ZRO.h;

  // ---------- pack helpers ----------
  const LD = [[78, 102], [66, 124], [66, 146]], RD = [[120, 102], [132, 124], [132, 146]];
  const Lr = (ex, ey, x, y) => [[78, 102], [ex, ey], [x, y]];
  const Rr = (ex, ey, x, y) => [[120, 102], [ex, ey], [x, y]];
  const up = (a, d) => a.map(([x, y]) => [x, y + d]);
  // redraw the forearm half of an arm + hand in front (for hands that touch the face / chest)
  const front = (a, d = 0) => {
    const [p0, p1, p2] = up(a, d);
    const m = [(p0[0] + 2 * p1[0] + p2[0]) / 4, (p0[1] + 2 * p1[1] + p2[1]) / 4];
    const c = [(p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2];
    return tube(`M${n(m[0])} ${n(m[1])} Q${n(c[0])} ${n(c[1])} ${n(p2[0])} ${n(p2[1])}`, 9) + hand(p2);
  };
  // little stick sticking out of a hand (finger / thumb), angle in degrees (0 = right, -90 = up)
  const finger = (x, y, ang, len = 9, from = 5) => {
    const r = ang * Math.PI / 180, c = Math.cos(r), s = Math.sin(r);
    const d = `M${n(x + c * from)} ${n(y + s * from)} l${n(c * len)} ${n(s * len)}`;
    return path(d, { w: 5.5 }) + path(d, { w: 2.2, stroke: PAPER });
  };
  const burst = (x, y, r1, r2, k = 8, w = 2.4, off = 0) => {
    let d = '';
    for (let i = 0; i < k; i++) { const a = (i / k) * Math.PI * 2 + off; d += `M${n(x + Math.cos(a) * r1)} ${n(y + Math.sin(a) * r1)} L${n(x + Math.cos(a) * r2)} ${n(y + Math.sin(a) * r2)} `; }
    return path(d, { w });
  };
  const puff = (x, y, s = 1, op = 1, fill = '#f3f0e8') => [[-7, 2, 6], [0, -3, 7.5], [7, 2, 6], [0, 4, 6]]
    .map(([ox, oy, r]) => circle(x + ox * s, y + oy * s, r * s, { fill, w: 2.4, op })).join('');
  const drop = (x, y, s = 1) => sweat(x, y, s);
  const tears = (x, y, len) => path(`M${x} ${y} q-3 ${n(len / 2)} -1 ${len}`, { w: 6 }) + path(`M${x} ${y} q-3 ${n(len / 2)} -1 ${len}`, { w: 3, stroke: SKY });
  const glasses = (x, y, rot = 0, sc = 1.25) => `<g transform="translate(${n(x)} ${n(y)}) rotate(${n(rot)}) scale(${sc})">` +
    `<rect x="-14" y="-4" width="12" height="8.5" rx="3.2" fill="${INK}"/><rect x="2" y="-4" width="12" height="8.5" rx="3.2" fill="${INK}"/>` +
    `<path d="M-2 -1 Q0 -3 2 -1 M14 -1 l6 -1" fill="none" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>` +
    `<path d="M-11 -1.5 l3.5 -1.6 M5 -1.5 l3.5 -1.6" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/></g>`;
  // glasses held by the tip of one temple arm at hand (x,y)
  const held = (x, y, rot, sc = 1.4) => { const r = rot * Math.PI / 180, ox = 19 * sc, oy = -1 * sc;
    return glasses(x - (ox * Math.cos(r) - oy * Math.sin(r)), y - (ox * Math.sin(r) + oy * Math.cos(r)), rot, sc); };
  const mic = (x, y, rot = 0) => `<g transform="translate(${n(x)} ${n(y)}) rotate(${n(rot)})">` +
    `<rect x="-3.5" y="-1" width="7" height="20" rx="3" fill="${INK}"/>` +
    `<circle cx="0" cy="-7" r="7.5" fill="#c9c9c9" stroke="${INK}" stroke-width="2.6"/>` +
    `<path d="M-5 -9 h10 M-5 -5 h10 M0 -13 v12" stroke="${INK}" stroke-width="1.3"/></g>`;
  // feet planted on the floor while the body is rotated/shifted (inverse of the body transform)
  const plant = (rot, dx, pts = [[84, 180], [114, 180]]) => pts.map(([x, y]) => {
    const r = -rot * Math.PI / 180, px = x - dx - 99, py = y - 184;
    return [n(99 + px * Math.cos(r) - py * Math.sin(r)), n(184 + px * Math.sin(r) + py * Math.cos(r))];
  });
  const COLORS = [RED, BLUE, GREEN, GOLD, PINK, SKY];
  const confetti = (t) => {
    if (t <= 0) return '';
    let s = '';
    for (let i = 0; i < 16; i++) {
      const a = -Math.PI / 2 + (i - 7.5) * 0.2, v = 9 + (i % 4) * 2.5;
      const tt = t + .7, x = 99 + Math.cos(a) * v * tt * 1.6, y = 30 + Math.sin(a) * v * tt + 1.6 * t * t;
      if (x < 10 || x > 188 || y < 6 || y > 186) continue;
      s += i % 3 === 2 ? circle(x, y, 2.8, { fill: COLORS[i % 6], w: 1.5 }) : rect(x - 2.5, y - 4, 5, 8, { fill: COLORS[i % 6], w: 1.5, r: 1, rot: i * 37 + t * 40 });
    }
    return s;
  };

  // ---------- 1) laughing ----------
  ZRO.define('laughing', {
    label: 'Laughing', cat: 'react', fps: 10, still: 5,
    frames: () => {
      const belly = (k) => ({ L: Lr(66, 128, 90 + k, 132), R: Rr(132, 128, 108 + k, 134) });
      const HA = [text(152, 62, 'HA', { size: 20, rot: 12 }), text(44, 58, 'HA', { size: 17, rot: -14 }), text(162, 36, 'HA', { size: 14, rot: 8 }), text(38, 32, 'HA', { size: 13, rot: -8 })];
      const ha = (k, j = 0) => HA.slice(0, k).map((s, i) => (i + j) % 2 ? s.replace(/y="(\d+)/, (m, v) => `y="${+v - 3}`) : s).join('');
      const dbl = (s, j) => ({ ...belly(s), hx: 101 + s, hy: 84, dy: 4 + (j % 2) * 2, dx: s * 1.5, rot: j % 2 ? 3 : -3, tilt: -10 + (j % 2) * 7, mouthShape: 'grin', mouth: 7, mouthW: 8, sy: j % 2 ? .97 : 1,
        top: ha(Math.min(4, j + 1), j) + (j % 2 ? drop(80 + s, 60, .7) + drop(124 + s, 56, .7) : drop(76 + s, 66, .6) + drop(128 + s, 62, .6)) });
      return [
        { mouthShape: 'smile', mouth: 2 },
        { mouthShape: 'grin', mouth: 4, tilt: 6, hy: 73, sy: 1.04, L: Lr(60, 118, 58, 98), R: Rr(140, 118, 142, 98), top: text(150, 58, 'HA', { size: 14, rot: 10 }) },
        { mouthShape: 'grin', mouth: 7, mouthW: 8, tilt: 10, hy: 71, sy: 1.06, L: Lr(58, 112, 54, 88), R: Rr(142, 112, 146, 88), top: ha(1) + motion(99, 40, 8, 'up') },
        dbl(-2, 0), dbl(2, 1), dbl(-2, 2), dbl(2, 3), dbl(-2, 4), dbl(2, 5), dbl(0, 6),
        { ...belly(0), hy: 79, dy: 2, tilt: -3, mouthShape: 'grin', mouth: 4, top: ha(1) },
      ];
    },
  });

  // ---------- 2) celebrating ----------
  ZRO.define('celebrating', {
    label: 'Celebrating', cat: 'react', fps: 10, still: 4,
    frames: () => {
      const armsUp = { L: Lr(60, 82, 52, 58), R: Rr(138, 82, 146, 58) };
      const tuck = [[88, 168], [110, 168]];
      return [
        { mouthShape: 'smile', mouth: 3 },
        { dy: 5, sy: .9, sx: 1.06, mouthShape: 'smile', L: Lr(68, 122, 76, 138), R: Rr(130, 122, 122, 138), K: [[78, 158], [120, 158]] },
        { lift: 10, sy: 1.1, sx: .95, mouthShape: 'grin', mouth: 6, ...armsUp, top: motion(99, 186, 10, 'down') },
        { lift: 22, ...armsUp, F: tuck, mouthShape: 'grin', mouth: 7, glint: true, top: confetti(1) },
        { lift: 26, ...armsUp, F: tuck, mouthShape: 'grin', mouth: 7, glint: true, top: confetti(2) + text(160, 70, 'WOO!', { size: 16, rot: 10 }) },
        { lift: 24, ...armsUp, F: tuck, mouthShape: 'grin', mouth: 7, top: confetti(3) + text(160, 72, 'WOO!', { size: 16, rot: 8 }) },
        { lift: 14, ...armsUp, mouthShape: 'grin', mouth: 6, top: confetti(4) },
        { lift: 4, sy: 1.04, ...armsUp, mouthShape: 'grin', mouth: 6, top: confetti(5) },
        { dy: 5, sy: .9, sx: 1.07, L: Lr(56, 96, 50, 76), R: Rr(142, 96, 148, 76), mouthShape: 'grin', mouth: 5, top: confetti(6) + motion(60, 186, 8, 'left') + motion(138, 186, 8, 'right') },
        { ...armsUp, mouthShape: 'grin', mouth: 6, glint: true, top: confetti(7) + sparkle(160, 50, 5) },
        { ...armsUp, dy: 1, mouthShape: 'grin', mouth: 5, top: confetti(8) + sparkle(40, 50, 4) },
        { mouthShape: 'smile', mouth: 3, L: Lr(62, 118, 60, 128), R: Rr(136, 118, 138, 128), top: confetti(9) },
      ];
    },
  });

  // ---------- 3) victory-dance ----------
  ZRO.define('victory-dance', {
    label: 'Victory dance', cat: 'react', fps: 8, still: 1,
    frames: () => {
      const pose = (side, hh, sway, st = '') => {
        const s = side; // 1 = right arm up
        const upA = s > 0 ? Rr(142, 92, 150, hh) : Lr(56, 92, 48, hh);
        const hip = s > 0 ? Lr(60, 122, 76, 134) : Rr(138, 122, 122, 134);
        const F = s > 0 ? [[84, 180], [116, 172]] : [[82, 172], [114, 180]];
        return { dx: sway * s, rot: 3 * s * Math.sign(sway), tilt: 6 * s, mouthShape: 'grin', mouth: 5,
          ...(s > 0 ? { R: upA, L: hip } : { L: upA, R: hip }), F, top: st };
      };
      return [
        pose(1, 60, 3), pose(1, 46, 5, sparkle(166, 40, 5) + star(176, 60, 5)), pose(1, 56, 4),
        { dy: 3, sy: .96, mouthShape: 'smile', mouth: 4, L: Lr(62, 120, 72, 128), R: Rr(136, 120, 126, 128) },
        pose(-1, 60, 3), pose(-1, 46, 5, sparkle(32, 40, 5) + star(22, 60, 5)), pose(-1, 56, 4),
        { dy: 3, sy: .96, mouthShape: 'smile', mouth: 4, L: Lr(62, 120, 72, 128), R: Rr(136, 120, 126, 128), glint: true },
      ];
    },
  });

  // ---------- 4) mind-blown ----------
  ZRO.define('mind-blown', {
    label: 'Mind blown', cat: 'react', fps: 10, still: 6,
    frames: () => {
      const tL = Lr(58, 92, 80, 68), tR = Rr(140, 92, 118, 68);
      const temples = () => ({ L: tL, R: tR });
      const fling = { L: Lr(58, 92, 40, 70), R: Rr(140, 92, 158, 70) };
      const cloud = (s, y) => puff(99, y, s);
      const sparks = (r, o) => burst(99, 54, r, r + 9, 10, 2.6, o);
      return [
        { mouthShape: 'flat' },
        { ...temples(), mouth: 3, brows: 'up' },
        { ...temples(), dy: 2, sy: .96, mouthShape: 'wavy', mouthW: 6, brows: 'up', dx: 1 },
        { ...temples(), dy: 3, sy: .94, mouthShape: 'wavy', mouthW: 6, brows: 'up', dx: -1, top: burst(99, 56, 22, 28, 6, 2.2) },
        { ...fling, lift: 4, shades: 'low', eyes: 'wide', brows: 'up', mouth: 7, mouthW: 6, over: cloud(1.5, 46) + sparks(24, 0) + star(66, 34, 6) + star(134, 30, 6) },
        { ...fling, lift: 6, shades: 'low', eyes: 'wide', brows: 'up', mouth: 7, mouthW: 6, over: cloud(1.9, 40) + sparks(34, .3) + star(52, 26, 7) + star(148, 24, 7) + text(160, 46, 'POOF', { size: 16, rot: 10 }) },
        { ...fling, lift: 3, shades: 'low', eyes: 'stars', mouth: 6, mouthW: 6, over: cloud(2.1, 36) + star(44, 22, 6) + star(156, 20, 6) + text(162, 48, 'POOF', { size: 16, rot: 8 }) },
        { L: Lr(58, 116, 54, 124), R: Rr(140, 116, 144, 124), shades: 'low', eyes: 'stars', mouth: 5, tilt: -6, over: puff(84, 44, 1.2) + puff(116, 38, 1.3) + star(62, 50, 5) },
        { L: Lr(58, 116, 54, 124), R: Rr(140, 116, 144, 124), shades: 'low', eyes: 'stars', mouth: 5, tilt: 6, over: puff(80, 36, 1) + puff(120, 30, 1.1, .8) + star(136, 50, 5) },
        { L: Lr(58, 116, 54, 124), R: Rr(140, 116, 144, 124), shades: 'low', eyes: 'x', mouth: 5, tilt: -5, over: puff(78, 26, .8, .6) + puff(122, 20, .9, .6) + star(70, 52, 4) },
        { L: Lr(58, 116, 54, 124), R: Rr(140, 116, 144, 124), shades: 'low', eyes: 'x', mouth: 4, tilt: 4, over: puff(120, 12, .7, .4) + star(130, 54, 4) },
        { shades: 'low', eyes: 'wide', brows: 'up', mouth: 4 },
        { shades: 'low', eyes: 'closed', mouth: 3 },
        { mouth: 3, glint: true },
      ];
    },
  });

  // ---------- 5) facepalm ----------
  ZRO.define('facepalm', {
    label: 'Facepalm', cat: 'react', fps: 8, still: 5,
    frames: () => {
      const face = (y) => Rr(148, 100, 106, y);
      const fp = (y, extra = {}) => ({ R: face(y), over: front(face(y)), tilt: 6, ...extra });
      return [
        { mouthShape: 'flat' },
        { mouthShape: 'flat', tilt: 4, brows: 'sad' },
        { mouthShape: 'flat', tilt: -5, R: Rr(150, 86, 152, 60), top: motion(160, 70, 8, 'up') },
        fp(74, { dx: -2, tilt: 10, mouth: 4, top: burst(108, 74, 22, 30, 7, 2.6) + text(150, 46, 'SLAP', { size: 15, rot: 10 }) }),
        fp(74, { tilt: 9, mouth: 3, top: burst(108, 74, 24, 29, 7, 2) }),
        fp(78, { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'frown' }),
        fp(82, { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'frown', dy: 1 }),
        fp(86, { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'frown', dy: 2 }),
        fp(90, { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'frown', dy: 2 }),
        fp(96, { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'flat', dy: 2, top: path('M116 82 q8 -2 10 -8 q4 4 10 2', { w: 2.4 }) }),
        { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'flat', dy: 1, tilt: 4 },
        { mouthShape: 'flat', tilt: 2 },
      ];
    },
  });

  // ---------- 6) shrug ----------
  ZRO.define('shrug', {
    label: 'Shrug', cat: 'react', fps: 8, still: 3,
    frames: () => {
      const palms = (y, o = 0) => ({ L: Lr(60, 120 + o, 46, y), R: Rr(138, 120 + o, 152, y) });
      const lines = (dy) => path(`M72 ${92 + dy} l-4 -6 M126 ${92 + dy} l4 -6`, { w: 2.4 });
      return [
        { mouthShape: 'flat' },
        { dy: 2, mouthShape: 'flat', L: Lr(64, 124, 62, 138), R: Rr(134, 124, 136, 138) },
        { dy: -3, ...palms(98), tilt: 8, brows: 'up', mouthShape: 'flat', mouthW: 6, top: lines(-3) },
        { dy: -5, ...palms(92, -2), tilt: 11, brows: 'up', mouthShape: 'flat', mouthW: 6, mouthX: 7, top: lines(-5) + text(160, 54, '?', { size: 18 }) },
        { dy: -4, ...palms(94, -2), tilt: 10, brows: 'up', mouthShape: 'flat', mouthW: 6, mouthX: 7, top: text(160, 52, '?', { size: 18 }) },
        { dy: -4, ...palms(94, -2), tilt: 10, brows: 'up', mouthShape: 'flat', mouthW: 6, mouthX: 7, top: text(160, 54, '?', { size: 18 }) },
        { dy: -3, ...palms(97), tilt: 9, brows: 'up', mouthShape: 'flat', mouthW: 5, top: text(160, 54, '?', { size: 16 }) },
        { dy: 1, sy: .98, L: Lr(62, 124, 56, 126), R: Rr(136, 124, 142, 126), tilt: 4, mouthShape: 'flat' },
        { dy: 0, mouthShape: 'flat', tilt: 1 },
        { mouthShape: 'flat' },
      ];
    },
  });

  // ---------- 7) surprised ----------
  ZRO.define('surprised', {
    label: 'Surprised', cat: 'react', fps: 10, still: 3,
    frames: () => {
      const wide = { shades: 'up', eyes: 'wide', brows: 'up', mouth: 7, mouthW: 5.5 };
      const flung = { L: Lr(56, 86, 46, 62), R: Rr(142, 86, 152, 58) };
      const bang = (x, y, s) => text(x, y, '!', { size: s });
      return [
        { mouthShape: 'flat' },
        { mouth: 2, tilt: 3 },
        { dy: 4, sy: .92, sx: 1.05, mouth: 2, L: Lr(70, 120, 84, 126), R: Rr(128, 120, 114, 126) },
        { ...wide, ...flung, dx: -10, lift: 14, rot: -8, F: [[80, 176], [112, 172]], top: bang(154, 46, 34) + motion(150, 130, 14, 'right') },
        { ...wide, ...flung, dx: -12, lift: 8, rot: -5, top: bang(152, 44, 38) + motion(146, 136, 10, 'right') },
        { ...wide, dx: -12, sy: .92, sx: 1.06, dy: 3, L: Lr(56, 96, 50, 80), R: Rr(142, 96, 148, 78), top: bang(150, 46, 32) },
        { ...wide, dx: -12, L: Lr(56, 98, 52, 84), R: Rr(142, 98, 146, 82), top: bang(153, 48, 32) },
        { ...wide, dx: -12, L: Lr(56, 98, 52, 84), R: Rr(142, 98, 146, 82), mouth: 6, top: bang(149, 46, 30) },
        { dx: -8, shades: 'low', eyes: 'open', mouth: 3, L: Lr(62, 120, 60, 130), R: Rr(136, 120, 138, 130) },
        { dx: -4, mouth: 2 },
      ];
    },
  });

  // ---------- 8) nodding ----------
  ZRO.define('nodding', {
    label: 'Nodding', cat: 'react', fps: 8, still: 2,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((i) => {
      const hy = [74, 80, 86, 80, 74, 80, 86, 79][i], low = i % 4 === 2;
      return { hy, dy: low ? 1 : 0, tilt: [0, 3, 5, 2, 0, 3, 5, 2][i], mouthShape: 'smile', mouth: low ? 2 : 3, brows: i % 4 === 0 ? 'up' : undefined,
        top: (i % 4 === 1 ? motion(130, 68, 9, 'down') : i % 4 === 3 ? motion(130, 72, 9, 'up') : '') + (low ? text(i < 4 ? 150 : 46, 56, 'YEP', { size: 15, rot: i < 4 ? 8 : -8 }) : '') };
    }),
  });

  // ---------- 9) shaking-head ----------
  ZRO.define('shaking-head', {
    label: 'Shaking head', cat: 'react', fps: 10, still: 2,
    frames: () => {
      const cross = { L: Lr(96, 128, 116, 118), R: Rr(102, 128, 82, 118) };
      return [0, 1, 2, 3, 4, 5, 6, 7].map((i) => ({
        ...cross, hx: [99, 93, 89, 93, 99, 105, 109, 105][i], tilt: [0, -10, -15, -10, 0, 10, 15, 10][i], mouthX: [4, -1, -4, -1, 4, 9, 11, 9][i],
        mouthShape: 'frown', mouthW: 5, brows: 'angry',
        top: (i === 2 ? motion(116, 72, 10, 'right') : i === 6 ? motion(82, 72, 10, 'left') : '') +
          (i < 4 ? text(156, 50, 'NOPE', { size: 15, rot: 8 }) : text(44, 50, 'NOPE', { size: 15, rot: -8 })),
      }));
    },
  });

  // ---------- 10) clapping ----------
  ZRO.define('clapping', {
    label: 'Clapping', cat: 'react', fps: 10, still: 2,
    frames: () => {
      const apart = { L: Lr(56, 124, 76, 108), R: Rr(142, 124, 122, 108) };
      const mid = { L: Lr(60, 124, 86, 110), R: Rr(138, 124, 112, 110) };
      const clap = { L: Lr(64, 126, 94, 112), R: Rr(134, 126, 104, 112) };
      const imp = burst(99, 110, 14, 22, 8, 2.6, .2);
      return [
        { ...apart, mouthShape: 'grin', mouth: 4 },
        { ...mid, mouthShape: 'grin', mouth: 5, dy: 1 },
        { ...clap, mouthShape: 'grin', mouth: 6, dy: 2, glint: true, top: imp + text(152, 70, 'CLAP', { size: 15, rot: 10 }) },
        { ...mid, mouthShape: 'grin', mouth: 5, dy: 1, top: star(158, 76, 5) },
        { ...apart, mouthShape: 'grin', mouth: 4 },
        { ...mid, mouthShape: 'grin', mouth: 5, dy: 1 },
        { ...clap, mouthShape: 'grin', mouth: 6, dy: 2, top: imp + text(46, 70, 'CLAP', { size: 15, rot: -10 }) },
        { ...mid, mouthShape: 'grin', mouth: 5, dy: 1, top: star(40, 76, 5) },
      ];
    },
  });

  // ---------- 11) heart ----------
  ZRO.define('heart', {
    label: 'Heart hands', cat: 'react', fps: 8, still: 3,
    frames: () => {
      const hh = (s) => {
        const L = Lr(62, 120, 99 - 9 * s, 104), R = Rr(136, 120, 99 + 9 * s, 104);
        return { L, R, over: heart(99, 102, s) + hand(L[2]) + hand(R[2]) };
      };
      const fl = (x, y, s, op = 1) => `<g opacity="${op}">${heart(x, y, s)}</g>`;
      const base = { mouthShape: 'smile', mouth: 3, blush: true };
      const mk = (s, extra = {}) => { const o = hh(s); return { ...base, ...o, ...extra, over: o.over + (extra.over || '') }; };
      return [
        { mouthShape: 'smile', mouth: 2 },
        { ...base, L: Lr(64, 124, 86, 120), R: Rr(134, 124, 112, 120) },
        mk(1.2),
        mk(1.45, { shades: 'low', eyes: 'hearts', top: sparkle(70, 92, 4) + sparkle(128, 90, 4) }),
        mk(1.25, { shades: 'low', eyes: 'hearts' }),
        mk(1.3, { shades: 'low', eyes: 'hearts', top: fl(128, 74, .8) }),
        mk(1.2, { shades: 'low', eyes: 'hearts', top: fl(140, 58, 1.05) }),
        mk(1.3, { shades: 'low', eyes: 'hearts', top: fl(150, 42, 1.2) + fl(124, 70, .5) }),
        mk(1.2, { shades: 'low', eyes: 'hearts', top: fl(156, 26, 1.1, .7) + fl(122, 54, .6) }),
        mk(1.25, { top: fl(162, 10, .9, .4) + fl(118, 38, .6, .7) }),
        { ...base, L: Lr(64, 124, 84, 122), R: Rr(134, 124, 114, 122), top: fl(114, 22, .5, .4) },
        { mouthShape: 'smile', mouth: 3, blush: true, glint: true },
      ];
    },
  });

  // ---------- 12) blush ----------
  ZRO.define('blush', {
    label: 'Blushing', cat: 'react', fps: 7, still: 3,
    frames: () => {
      const hatch = (on) => on ? path('M83 79 l3 -4 M87 80 l3 -4 M110 79 l3 -4 M114 80 l3 -4', { w: 1.6, stroke: '#e0607e' }) : '';
      const rub = (y, x = 118) => Rr(144, 84, x, y);
      const shy = (i) => {
        const a = i % 2;
        return { R: rub(a ? 60 : 66, a ? 120 : 117), L: Lr(70, 128, 92, 136), tilt: a ? -10 : -8, dy: a, shades: 'low', eyes: 'happy', blush: true,
          mouthShape: 'wavy', mouthW: 4, mouthX: 3, head: hatch(true), F: a ? [[84, 180], [110, 178]] : [[84, 180], [116, 180]],
          top: path(`M${a ? 128 : 126} ${a ? 54 : 58} l5 -3 M${a ? 130 : 128} ${a ? 64 : 68} l6 0`, { w: 2.2 }) + (i === 3 || i === 4 ? text(46, 52, 'hehe', { size: 14, rot: -8 }) : '') + (i === 6 ? heart(152, 40, .6) : '') };
      };
      return [
        { mouthShape: 'smile', mouth: 2 },
        { mouthShape: 'smile', mouth: 2, blush: true, tilt: -4, R: rub(80, 132) },
        shy(1), shy(2), shy(3), shy(4), shy(5), shy(6), shy(7),
        { R: rub(66, 118), L: Lr(70, 128, 92, 136), tilt: -6, blush: true, mouthShape: 'smile', mouth: 2, mouthX: 3 },
      ];
    },
  });

  // ---------- 13) angry ----------
  ZRO.define('angry', {
    label: 'Angry', cat: 'react', fps: 10, still: 1,
    frames: () => {
      const fists = (j) => ({ L: Lr(56, 118, 64 + j, 120), R: Rr(142, 118, 134 - j, 120) });
      const tint = `<circle cx="99" cy="76" r="15" fill="${RED}" opacity=".32"/>`;
      const vein = path('M108 60 q3 -1 3 -4 M116 60 q-3 -1 -3 -4 M108 66 q3 1 3 4 M116 66 q-3 1 -3 4', { w: 2.4, stroke: RED });
      const steam = (ph) => [0, 1].map((k) => { const p = (ph + k * 2) % 4; return puff(k ? 128 + p * 3 : 70 - p * 3, 62 - p * 10, .55 + p * .12, 1 - p * .2); }).join('');
      const ground = (x) => path(`M${x - 18} 189 l-6 2 M${x + 18} 189 l6 2 M${x - 14} 183 l-7 -4 M${x + 14} 183 l7 -4`, { w: 2.4 });
      const base = (j, ph, x) => ({ ...fists(j), brows: 'angry', mouthShape: 'frown', mouthW: 7, mouth: 3, head: tint + vein, dx: j % 2 ? 1 : -1, top: steam(ph) + (x || '') });
      const lUp = { F: [[82, 164], [114, 180]], K: [[74, 150], [113, 162]] };
      const rUp = { F: [[84, 180], [116, 164]], K: [[85, 162], [124, 150]] };
      return [
        { ...base(0, 0), ...lUp, dy: -2, sy: 1.03 },
        { ...base(1, 1, ground(84) + text(156, 44, 'GRR', { size: 16, rot: 8 })), sy: .94, dy: 3 },
        { ...base(0, 2, text(156, 46, 'GRR', { size: 16, rot: 6 })), dy: 1 },
        { ...base(1, 3), ...rUp, dy: -2, sy: 1.03 },
        { ...base(0, 0, ground(114) + text(42, 44, 'GRR', { size: 16, rot: -8 })), sy: .94, dy: 3 },
        { ...base(1, 1, text(42, 46, 'GRR', { size: 16, rot: -6 })), dy: 1 },
        { ...base(0, 2), ...lUp, dy: -2, sy: 1.03 },
        { ...base(1, 3, ground(84)), sy: .94, dy: 3 },
        { ...base(0, 0), ...rUp, dy: -2, sy: 1.03 },
        { ...base(1, 1, ground(114)), sy: .94, dy: 3 },
      ];
    },
  });

  // ---------- 14) crying ----------
  ZRO.define('crying', {
    label: 'Crying', cat: 'react', fps: 8, still: 5,
    frames: () => {
      const streams = (len) => tears(93, 76, len) + tears(106, 76, len);
      const fall = (ph) => [0, 1, 2].map((k) => { const p = (ph + k) % 3; return drop(k % 2 ? 128 + p * 6 : 70 - p * 6, 84 + p * 14 + k * 4, .8); }).join('');
      const sob = (i, extra = {}) => ({ shades: 'up', eyes: 'closed', brows: 'sad', mouth: i % 2 ? 5 : 7, mouthW: 6, mouthX: 4, dy: i % 2 ? 2 : 0, sy: i % 2 ? .97 : 1.01,
        L: Lr(64, 126, 70, 140 - (i % 2) * 3), R: Rr(134, 126, 128, 140 - (i % 2) * 3),
        head: streams(i % 2 ? 18 : 22), top: fall(i) + (i === 3 || i === 4 ? text(156, 44, 'WAAH', { size: 15, rot: 8 }) : ''), ...extra });
      const wipe = Lr(56, 100, 90, 82);
      return [
        { mouthShape: 'frown' },
        { mouthShape: 'wavy', mouthW: 5, brows: 'sad', dy: 1 },
        { shades: 'low', eyes: 'closed', brows: 'sad', mouthShape: 'wavy', mouthW: 6, head: streams(8) },
        sob(1), sob(2), sob(3), sob(4), sob(5), sob(6),
        sob(7, { L: wipe, over: front(wipe, 2) }),
        sob(8, { L: Lr(56, 102, 88, 86), over: front(Lr(56, 102, 88, 86)) }),
        { shades: 'up', eyes: 'closed', brows: 'sad', mouthShape: 'wavy', mouthW: 5, head: streams(14), top: text(150, 50, 'sniff', { size: 13, rot: 6 }) },
      ];
    },
  });

  // ---------- 15) nervous ----------
  ZRO.define('nervous', {
    label: 'Nervous', cat: 'react', fps: 10, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => {
      const a = i % 2, tug = Rr(140, 122, a ? 113 : 110, a ? 101 : 97);
      const j = [0, 1, 0, -1][i % 4];
      const drops = [drop(118, 58, 1)];
      const ph = i % 4;
      drops.push(drop(122 + ph * 6, 50 - ph * 4, .7), drop(76 - ph * 5, 56 - ph * 3, .7));
      return { dx: j, tilt: j * 2, brows: 'sad', mouthShape: 'wavy', mouthW: 6, mouth: 3, R: tug, over: front(tug) + path(`M100 ${a ? 100 : 97} L${a ? 109 : 106} ${a ? 102 : 98}`, { w: 2.4 }),
        L: Lr(68, 126, 74 + j, 142), K: [[86 + j, 162], [112 - j, 162]],
        top: drops.join('') + (i === 4 || i === 5 ? text(156, 40, 'gulp', { size: 14, rot: 8 }) : '') + (a ? motion(122, 102, 6, 'right') : '') };
    }),
  });

  // ---------- 16) eyebrow-raise ----------
  ZRO.define('eyebrow-raise', {
    label: 'Eyebrow raise', cat: 'react', fps: 6, still: 5,
    frames: () => {
      const chin = Rr(140, 120, 110, 94);
      const brows = (r) => path('M85 68 L97 70', { w: 3.6 }) + path(`M101 ${n(67 - r)} Q107 ${n(61 - r * 1.2)} 115 ${n(66 - r * .8)}`, { w: 3.6 });
      const b = (r, extra = {}) => ({ shades: 'low', eyes: 'open', R: chin, tilt: 5, mouthShape: 'smile', mouth: 1, mouthW: 3, mouthX: 8, head: brows(r), ...extra });
      return [
        { mouthShape: 'flat' },
        { mouthShape: 'flat', R: chin, tilt: 3 },
        b(0, { tilt: 4, mouthShape: 'flat' }),
        b(3),
        b(6, { top: text(150, 50, '?', { size: 20 }) }),
        b(5, { glint: true, top: text(150, 52, '?', { size: 20 }) + sparkle(124, 58, 4) }),
        b(5, { top: text(150, 52, '?', { size: 20 }) }),
        b(1, { top: text(150, 52, '?', { size: 18 }) }),
        b(6, { top: text(150, 50, '?', { size: 22 }) }),
        b(5, { top: text(150, 52, '?', { size: 20 }) }),
      ];
    },
  });

  // ---------- 17) wink ----------
  ZRO.define('wink', {
    label: 'Wink', cat: 'react', fps: 8, still: 4,
    frames: () => {
      const thumb = (y) => ({ R: Rr(142, 112, 148, y), over: finger(148, y, -90, 8) });
      return [
        { mouthShape: 'smile', mouth: 2 },
        { mouthShape: 'smile', mouth: 2, tilt: -3, dy: 1, shades: 'low', eyes: 'open' },
        { ...thumb(104), tilt: -6, shades: 'low', eyes: 'wink', mouthShape: 'smile', mouth: 4, mouthX: 7 },
        { ...thumb(96), tilt: -7, shades: 'low', eyes: 'wink', mouthShape: 'grin', mouth: 4, mouthX: 7, top: sparkle(124, 62, 4) },
        { ...thumb(94), tilt: -7, shades: 'low', eyes: 'wink', mouthShape: 'grin', mouth: 4, mouthX: 7, top: star(128, 56, 8) + sparkle(140, 46, 4) },
        { ...thumb(95), tilt: -7, shades: 'low', eyes: 'wink', mouthShape: 'grin', mouth: 4, mouthX: 7, top: star(130, 54, 6) + sparkle(142, 44, 3) },
        { ...thumb(96), tilt: -6, shades: 'low', eyes: 'wink', mouthShape: 'smile', mouth: 4, mouthX: 7, top: sparkle(132, 52, 3) },
        { ...thumb(102), tilt: -4, shades: 'low', eyes: 'open', mouthShape: 'smile', mouth: 3 },
        { tilt: -2, mouthShape: 'smile', mouth: 3, glint: true },
        { mouthShape: 'smile', mouth: 2, glint: true },
      ];
    },
  });

  // ---------- 18) shades-off ----------
  ZRO.define('shades-off', {
    label: 'Shades off', cat: 'react', fps: 8, still: 6,
    frames: () => {
      const grab = Rr(144, 98, 114, 74);
      const holding = (x, y, rot, ex = 150, ey = 104) => { const a = Rr(ex, ey, x, y); return { R: a, over: held(x, y, rot) + front(a) }; };
      const reveal = { shades: 'off', brows: 'up' };
      const eyeSpark = sparkle(80, 64, 4) + sparkle(118, 62, 4);
      return [
        { mouthShape: 'flat' },
        { R: grab, over: front(grab), tilt: -3, mouthShape: 'flat' },
        { R: grab, over: front(grab), tilt: -2, hy: 78, mouthShape: 'flat', dy: 1 },
        { ...holding(150, 82, 170), ...reveal, eyes: 'wide', tilt: 7, mouth: 4, top: motion(116, 84, 8, 'left') + eyeSpark },
        { ...holding(150, 72, 160, 150, 96), ...reveal, eyes: 'open', tilt: 8, mouthShape: 'smile', mouth: 3, top: eyeSpark + star(72, 58, 5) },
        { ...holding(146, 80, 196, 146, 100), ...reveal, eyes: 'open', tilt: 6, mouthShape: 'smile', mouth: 3, top: sparkle(118, 62, 5) },
        { ...holding(146, 80, 196, 146, 100), ...reveal, eyes: 'open', tilt: 6, mouthShape: 'grin', mouth: 3, top: star(120, 58, 6) },
        { ...holding(146, 81, 200, 146, 100), shades: 'off', eyes: 'closed', tilt: 6, mouthShape: 'grin', mouth: 3 },
        { ...holding(146, 80, 196, 146, 100), ...reveal, eyes: 'open', tilt: 5, mouthShape: 'smile', mouth: 3, top: sparkle(80, 64, 3) },
        { ...holding(146, 80, 196, 146, 100), shades: 'off', eyes: 'open', tilt: 5, mouthShape: 'smile', mouth: 3 },
        { ...holding(134, 78, 190, 152, 100), shades: 'off', eyes: 'open', tilt: 2, mouthShape: 'smile', mouth: 2, top: motion(152, 78, 8, 'right') },
        { R: grab, over: front(grab), mouthShape: 'flat' },
      ];
    },
  });

  // ---------- 19) shades-on ----------
  ZRO.define('shades-on', {
    label: 'Deal with it', cat: 'react', fps: 8, still: 6,
    frames: () => {
      const hold = (x, y, rot, ex, ey) => { const a = Rr(ex, ey, x, y); return { R: a, over: held(x, y, rot) + front(a) }; };
      const off = { shades: 'off', eyes: 'open', mouthShape: 'smile', mouth: 2, mouthX: 7 };
      const deal = (s = 14, glint = true) => ({ glint, mouthShape: 'smile', mouth: 2, mouthX: 7, L: Lr(60, 122, 76, 134), R: Rr(140, 122, 122, 134),
        top: text(99, 28, 'DEAL WITH IT', { size: s }) });
      return [
        { ...off, ...hold(136, 132, 250, 136, 124) },
        { ...off, ...hold(138, 128, 260, 138, 122), dy: 1, eyes: 'happy' },
        { ...off, ...hold(154, 100, 200, 150, 126), top: motion(160, 130, 10, 'down') },
        { ...off, ...hold(150, 62, 110, 156, 96), top: motion(170, 76, 8, 'down') + sparkle(170, 44, 4) },
        { ...off, eyes: 'wide', R: Rr(150, 96, 116, 74), over: glasses(99, 74, -8, 1) + front(Rr(150, 96, 116, 74)), top: motion(140, 64, 8, 'right') },
        { glint: true, mouthShape: 'smile', mouth: 2, mouthX: 7, R: Rr(146, 98, 118, 76), over: front(Rr(146, 98, 118, 76)), top: star(124, 64, 8) + sparkle(76, 60, 5) },
        { ...deal(15), top: text(99, 28, 'DEAL WITH IT', { size: 15 }) + star(128, 66, 6) },
        { ...deal(14), dy: 1 },
        deal(14, false),
        { ...deal(14), top: text(99, 28, 'DEAL WITH IT', { size: 14 }) + sparkle(120, 66, 4) },
        { ...deal(14), dy: 1, glint: false },
        { ...deal(14) },
      ];
    },
  });

  // ---------- 20) finger-guns ----------
  ZRO.define('finger-guns', {
    label: 'Finger guns', cat: 'react', fps: 10, still: 3,
    frames: () => {
      const R0 = (k) => Rr(140, 114, 154, 98 - k * 8), L0 = (k) => Lr(58, 114, 44, 98 - k * 8);
      const g = (rk, lk, extra = {}) => ({
        R: R0(rk), L: L0(lk), mouthShape: 'grin', mouth: 4, mouthX: 6,
        over: finger(154, 98 - rk * 8, -rk * 28, 10) + finger(154, 98 - rk * 8, -80, 5) + finger(44, 98 - lk * 8, 180 + lk * 28, 10) + finger(44, 98 - lk * 8, -100, 5), ...extra,
      });
      const pewR = star(176, 76, 7) + text(176, 60, 'PEW', { size: 14, rot: 10 }) + motion(140, 100, 8, 'left');
      const pewL = star(22, 76, 7) + text(24, 60, 'PEW', { size: 14, rot: -10 }) + motion(58, 100, 8, 'right');
      return [
        { mouthShape: 'smile', mouth: 2 },
        { dy: 2, sy: .96, tilt: -3, mouthShape: 'smile', mouth: 2, L: Lr(62, 124, 82, 118), R: Rr(136, 124, 116, 118) },
        g(0, 0, { tilt: 4, glint: true }),
        g(1, 0, { tilt: 7, top: pewR }),
        g(0, 0, { tilt: 4 }),
        g(0, 1, { tilt: -7, top: pewL }),
        g(0, 0, { tilt: -4 }),
        g(1, 0, { tilt: 7, top: pewR }),
        g(0, 1, { tilt: -7, top: pewL }),
        g(0, 0, { tilt: 3, glint: true, top: sparkle(124, 64, 4) }),
      ];
    },
  });

  // ---------- 21) peace ----------
  ZRO.define('peace', {
    label: 'Peace', cat: 'react', fps: 7, still: 4,
    frames: () => {
      const hip = Lr(56, 118, 76, 136);
      const v = (x, y, spread = 1) => ({ R: Rr(150, 98, x, y), over: finger(x, y, -90 - 14 * spread, 10) + finger(x, y, -90 + 14 * spread, 10) + hand([x, y]) });
      const pose = (x, y, tilt, extra = {}) => ({ ...v(x, y, extra.spread ?? 1), L: hip, tilt, mouthShape: 'tongue', mouth: 3, mouthX: 6, ...extra });
      return [
        { mouthShape: 'smile', mouth: 2 },
        { L: hip, R: Rr(134, 124, 136, 122), dy: 1, mouthShape: 'smile', mouth: 2, tilt: -3 },
        { L: hip, R: Rr(150, 104, 152, 86), mouthShape: 'smile', mouth: 3, tilt: 4, top: motion(164, 100, 9, 'down') },
        pose(140, 64, 13, { sy: 1.03 }),
        pose(140, 69, 9, { glint: true }),
        pose(140, 69, 9, { top: sparkle(160, 46, 5) }),
        pose(140, 69, 9, { top: sparkle(160, 46, 3) + sparkle(168, 60, 3) }),
        pose(140, 70, 10, { dy: 1 }),
        pose(142, 67, 9, { spread: 1.4, top: star(162, 48, 6) }),
        pose(140, 69, 9, { spread: 1 }),
      ];
    },
  });

  // ---------- 22) salute ----------
  ZRO.define('salute', {
    label: 'Salute', cat: 'react', fps: 8, still: 4,
    frames: () => {
      const F = [[90, 180], [108, 180]];
      const blade = (x, y) => `<ellipse cx="${x}" cy="${y}" rx="9" ry="4.5" transform="rotate(-18 ${x} ${y})" fill="${PAPER}" stroke="${INK}" stroke-width="3.2"/>`;
      const sal = (x, y, extra = {}) => { const a = Rr(146, 82, x, y); return { R: a, over: front(a) + blade(x - 4, y - 1), F, sy: 1.03, brows: 'angry', mouthShape: 'flat', mouthW: 4, L: Lr(70, 124, 74, 146), ...extra }; };
      return [
        { mouthShape: 'flat' },
        { F, sy: 1.03, mouthShape: 'flat', brows: 'angry', L: Lr(70, 124, 74, 146), R: Rr(128, 124, 124, 146) },
        { F, sy: 1.03, mouthShape: 'flat', brows: 'angry', L: Lr(70, 124, 74, 146), R: Rr(150, 104, 148, 86), top: motion(164, 96, 9, 'down') },
        sal(116, 60, { top: burst(118, 58, 16, 22, 5, 2.4, -2.6) + text(150, 36, 'SNAP', { size: 13, rot: 10 }) }),
        sal(117, 59, { glint: true }),
        sal(116, 60, { top: sparkle(140, 46, 4) }),
        sal(116, 60, { dy: 1 }),
        sal(116, 60, { glint: true }),
        { F, sy: 1.03, mouthShape: 'flat', brows: 'angry', L: Lr(70, 124, 74, 146), R: Rr(134, 124, 126, 146), top: motion(140, 118, 10, 'down') },
        { F, sy: 1.02, mouthShape: 'smile', mouth: 2, L: Lr(70, 124, 74, 146), R: Rr(128, 124, 124, 146) },
      ];
    },
  });

  // ---------- 23) bow ----------
  ZRO.define('bow', {
    label: 'Bow', cat: 'react', fps: 8, still: 6,
    frames: () => {
      const shadow = `<ellipse cx="99" cy="189" rx="34" ry="4" fill="${INK}" opacity=".16"/>`;
      const b = (rot, extra = {}) => {
        const dx = -40 * Math.sin(rot * Math.PI / 180);
        return { rot, dx, F: plant(rot, dx), noShadow: true, tilt: rot * .5, R: Rr(130, 124, 104, 122), L: Lr(70, 120, 80, 132), mouthShape: 'smile', mouth: 2, ...extra,
          top: shadow + (extra.top || '') };
      };
      return [
        { mouthShape: 'smile', mouth: 2 },
        { sy: 1.04, tilt: -4, mouthShape: 'smile', mouth: 2, R: Rr(134, 118, 108, 120), L: Lr(66, 120, 80, 132) },
        b(10, { R: Rr(132, 122, 104, 122) }),
        b(24),
        b(32, { mouthShape: 'flat', top: motion(150, 70, 10, 'down') }),
        b(29, { mouthShape: 'flat' }),
        b(29, { mouthShape: 'flat' }),
        b(29, { mouthShape: 'flat', dy: 1 }),
        b(16, { top: motion(140, 80, 9, 'up') }),
        { sy: 1.03, tilt: -3, mouthShape: 'grin', mouth: 4, glint: true, top: sparkle(124, 60, 5) + sparkle(70, 52, 3) },
        { mouthShape: 'smile', mouth: 3, glint: true },
      ];
    },
  });

  // ---------- 24) flex ----------
  ZRO.define('flex', {
    label: 'Flex', cat: 'react', fps: 8, still: 4,
    frames: () => {
      const FL = Lr(46, 106, 58, 74), FR = Rr(152, 106, 140, 74);
      const bump = (r) => path(`M56 ${99} Q63 ${n(92 - r * 1.6)} 72 ${98}`, { w: 3.5, fill: PAPER }) + path(`M126 ${98} Q135 ${n(92 - r * 1.6)} 142 ${99}`, { w: 3.5, fill: PAPER });
      const fx = (r, extra = {}) => ({ L: FL, R: FR, sx: 1.04, sy: 1.02, brows: 'angry', mouthShape: 'grin', mouth: 4, mouthW: 6, over: bump(r), ...extra });
      return [
        { mouthShape: 'flat' },
        { dy: 4, sy: .93, sx: 1.04, mouthShape: 'flat', brows: 'angry', L: Lr(70, 124, 86, 134), R: Rr(128, 124, 112, 134) },
        fx(5, { top: motion(48, 64, 8, 'up') + motion(150, 64, 8, 'up') }),
        fx(7.5, { top: sparkle(52, 88, 4) + sparkle(146, 88, 4) }),
        fx(9, { glint: true, top: star(44, 86, 6) + star(154, 86, 6) + sparkle(64, 78, 4) + sparkle(134, 78, 4) }),
        fx(8.5, { top: sparkle(46, 82, 5) + sparkle(152, 82, 5) }),
        fx(7, { dy: 1, top: sparkle(50, 92, 3) }),
        fx(9, { glint: true, top: star(46, 84, 6) + star(152, 84, 6) }),
        fx(8.5, { top: sparkle(148, 92, 4) }),
        fx(6, { dy: 1 }),
      ];
    },
  });

  // ---------- 25) mic-drop ----------
  ZRO.define('mic-drop', {
    label: 'Mic drop', cat: 'react', fps: 9, still: 7,
    frames: () => {
      const hip = Lr(56, 118, 76, 136);
      const holdA = (x, y) => Rr(150, 112, x, y);
      const open = (x, y) => finger(x, y, 30, 6) + finger(x, y, 70, 6) + finger(x, y, 110, 6);
      const cross = { L: Lr(96, 128, 116, 118), R: Rr(102, 128, 82, 118) };
      const boom = (s, x = 150, y = 150) => text(x, y, 'BOOM', { size: s, rot: -8 });
      return [
        { R: holdA(150, 92), L: hip, over: mic(150, 84) + hand([150, 92]), tilt: -4, mouthShape: 'smile', mouth: 2 },
        { R: holdA(156, 78), L: hip, over: mic(156, 70) + hand([156, 78]), tilt: -6, mouthShape: 'smile', mouth: 2, glint: true },
        { R: holdA(156, 76), L: hip, over: mic(156, 68) + hand([156, 76]), tilt: -6, mouthShape: 'flat', mouthX: 7, glint: true },
        { R: holdA(156, 76), L: hip, over: open(156, 76) + mic(156, 96, 10), tilt: -6, mouthShape: 'flat', mouthX: 7, top: motion(156, 80, 6, 'up') },
        { R: holdA(156, 78), L: hip, over: open(156, 78) + mic(157, 122, 30), tilt: -6, mouthShape: 'flat', mouthX: 7, top: motion(157, 102, 8, 'up') },
        { R: holdA(156, 78), L: hip, over: open(156, 78) + mic(158, 150, 60), tilt: -6, mouthShape: 'flat', mouthX: 7, top: motion(158, 128, 10, 'up') },
        { R: holdA(154, 80), L: hip, over: mic(160, 172, 88), tilt: -6, mouthShape: 'flat', mouthX: 7, top: motion(160, 152, 10, 'up') },
        { R: holdA(154, 82), L: hip, over: mic(160, 180, 90), dy: 1, tilt: -6, mouthShape: 'smile', mouth: 2, mouthX: 7,
          top: path('M146 184 l-10 -2 M148 176 l-9 -7 M156 170 l-3 -10 M166 170 l3 -10 M174 176 l9 -7 M178 184 l9 -2', { w: 2.6 }) + boom(24, 164, 146) },
        { ...cross, over: mic(164, 164, 140), tilt: 4, mouthShape: 'smile', mouth: 2, mouthX: 7, top: boom(22, 164, 142) },
        { ...cross, over: mic(168, 180, 200), tilt: 5, mouthShape: 'smile', mouth: 2, mouthX: 7, top: boom(18, 164, 146) + path('M154 186 l-5 -3 M182 186 l5 -3', { w: 2.2 }) },
        { ...cross, over: mic(166, 180, 270), tilt: 5, mouthShape: 'smile', mouth: 2, mouthX: 7, glint: true },
        { ...cross, over: mic(166, 180, 270), tilt: 5, mouthShape: 'smile', mouth: 2, mouthX: 7, top: sparkle(124, 60, 4) },
        { ...cross, over: mic(166, 180, 270), tilt: 4, mouthShape: 'smile', mouth: 2, mouthX: 7, dy: 1 },
      ];
    },
  });
})();
