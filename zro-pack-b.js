// PACK B — "swarm": Zro leading his agent crew (Neon, Claude, Grok, GPT) + system states.
// Frame-by-frame poses only (no tweening). Stage 200x200; Zro head (99,76), shoulders (78,102)/(120,102).
(() => {
  const { INK, PAPER, GOLD, RED, GREEN, SKY, PINK, n, path, circle, rect, text, sparkle, star, heart, bubble, motion, sweat, agent, tube } = ZRO.h;

  // ---------- shared bits ----------
  const AG = [['N', '#62d6ff'], ['C', '#ff9a5a'], ['G', '#c9c9d1'], ['O', '#57e3a0']];
  const bd = (i, x, y, s = 26) => agent(x, y, AG[i][0], AG[i][1], s);
  const bdc = (i, cx, cy, s = 26) => bd(i, cx - s / 2, cy - s / 2, s); // centred badge
  const ra = (hx, hy, ex, ey) => [[120, 102], [ex ?? (120 + hx) / 2 + 10, ey ?? (102 + hy) / 2 + 10], [hx, hy]];
  const la = (hx, hy, ex, ey) => [[78, 102], [ex ?? (78 + hx) / 2 - 10, ey ?? (102 + hy) / 2 + 10], [hx, hy]];
  const G = (x, y, rot, s, inner, op) => `<g transform="translate(${n(x)} ${n(y)}) rotate(${n(rot || 0)}) scale(${n(s ?? 1)})"${op != null ? ` opacity="${n(op)}"` : ''}>${inner}</g>`;
  const ring = (x, y, r, c = INK, w = 3, op) => `<circle cx="${n(x)}" cy="${n(y)}" r="${n(r)}" fill="none" stroke="${c}" stroke-width="${w}"${op != null ? ` opacity="${n(op)}"` : ''}/>`;
  const ell = (x, y, rx, ry, fill = PAPER, w = 3, rot = 0) => `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="${n(ry)}" fill="${fill}" stroke="${INK}" stroke-width="${w}"${rot ? ` transform="rotate(${n(rot)} ${n(x)} ${n(y)})"` : ''}/>`;
  const rad = (a) => a * Math.PI / 180;
  const arc = (cx, cy, r, a0, a1, o = {}) => path(`M${n(cx + r * Math.cos(rad(a0)))} ${n(cy + r * Math.sin(rad(a0)))} A${n(r)} ${n(r)} 0 ${Math.abs(a1 - a0) > 180 ? 1 : 0} 1 ${n(cx + r * Math.cos(rad(a1)))} ${n(cy + r * Math.sin(rad(a1)))}`, o);
  const burst = (x, y, r1, r2, k = 8, rot = 0, c = INK, w = 2.6) => {
    let d = ''; for (let i = 0; i < k; i++) { const a = rad(rot + i * 360 / k); d += `M${n(x + Math.cos(a) * r1)} ${n(y + Math.sin(a) * r1)} L${n(x + Math.cos(a) * r2)} ${n(y + Math.sin(a) * r2)} `; }
    return path(d, { w, stroke: c });
  };
  const chk = (x, y, s = 6, c = INK, w = 3) => path(`M${n(x - s)} ${n(y)} l${n(s * .7)} ${n(s * .7)} l${n(s * 1.4)} ${n(-s * 1.5)}`, { w, stroke: c });
  const bigChk = (x, y, s, c = GREEN) => chk(x, y, s, INK, s * .9) + chk(x, y, s, c, s * .45);
  const thumb = (h) => path(`M${n(h[0])} ${n(h[1] - 5)} v-9`, { w: 5 }) + path(`M${n(h[0])} ${n(h[1] - 5)} v-9`, { w: 2, stroke: PAPER });
  const note = (x, y, dbl) => `<ellipse cx="${n(x)}" cy="${n(y)}" rx="4.6" ry="3.4" transform="rotate(-20 ${n(x)} ${n(y)})" fill="${INK}"/>` +
    path(`M${n(x + 4)} ${n(y - 1)} V${n(y - 17)} ${dbl ? `H${n(x + 16)} V${n(y - 3)}` : `q5 3 6 9`}`, { w: 2.6 }) + (dbl ? `<ellipse cx="${n(x + 12)}" cy="${n(y - 2)}" rx="4.6" ry="3.4" transform="rotate(-20 ${n(x + 12)} ${n(y - 2)})" fill="${INK}"/>` : '');
  const fatPath = (d, c, w = 8) => path(d, { w: w + 5 }) + path(d, { w, stroke: c });
  // task card (local coords centred at 0,0)
  const card = (c, w = 20, h = 26) => rect(-w / 2, -h / 2, w, h, { r: 3, w: 2.6 }) + `<rect x="${n(-w / 2 + 1.5)}" y="${n(-h / 2 + 1.5)}" width="${n(w - 3)}" height="6" rx="1.5" fill="${c}"/>` +
    path(`M${n(-w / 2 + 4)} ${n(-h / 2 + 13)} h${n(w - 8)} M${n(-w / 2 + 4)} ${n(-h / 2 + 19)} h${n(w - 12)}`, { w: 2 });

  // =====================================================================
  // 1) BROADCAST — megaphone shout, sound arcs ripple, badges pop in.
  {
    const mega = (x, y, a, s = 1) => G(x, y, a, s, `<path d="M0 -5 L30 -15 L30 15 L0 5 Z" fill="${RED}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
      `<ellipse cx="30" cy="0" rx="5" ry="15" fill="${PAPER}" stroke="${INK}" stroke-width="3"/><rect x="-6" y="-5" width="7" height="10" rx="2" fill="${INK}"/>` +
      path('M12 6 l2 10', { w: 4.5 }));
    const spots = [[124, 22], [168, 30], [174, 118], [142, 150]];
    const K = [
      { a: 22, mx: 112, my: 92, hand: [124, 104], dy: 2, sy: .96, mouth: 1.5, arcs: [], pop: [] },
      { a: -6, mx: 112, my: 85, hand: [124, 98], dy: -1, sy: 1.04, mouth: 4, arcs: [], pop: [] },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 7, arcs: [1], pop: [[0, 32]], shake: -2 },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 6, arcs: [1, 2], pop: [[0, 26], [1, 32]], shake: 2 },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 7, arcs: [1, 2, 3], pop: [[0, 26], [1, 26], [2, 32]], shake: -2 },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 6, arcs: [2, 3], pop: [[0, 26], [1, 26], [2, 26], [3, 32]], shake: 2 },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 7, arcs: [1, 3], pop: [[0, 26], [1, 26], [2, 26], [3, 26]], bang: true },
      { a: -14, mx: 112, my: 84, hand: [123, 97], mouth: 6, arcs: [1, 2], pop: [[0, 26], [1, 26], [2, 26], [3, 26]], bang: true, shake: -1 },
      { a: 10, mx: 112, my: 90, hand: [124, 102], mouth: 3, smile: true, arcs: [], pop: [[0, 26], [1, 26], [2, 26], [3, 26]] },
      { a: 18, mx: 112, my: 92, hand: [124, 104], mouth: 3, smile: true, arcs: [], pop: [[0, 26], [1, 26], [2, 26], [3, 26]], glint: true },
    ];
    ZRO.define('broadcast', {
      label: 'Broadcast', cat: 'swarm', fps: 8, still: 4,
      frames: () => K.map((k) => {
        const bx = k.mx + 37 * Math.cos(rad(k.a)), by = k.my + 37 * Math.sin(rad(k.a));
        const arcs = k.arcs.map((i) => arc(bx, by, 8 + i * 10, k.a - 38, k.a + 38, { w: 3.4 })).join('');
        const pops = k.pop.map(([i, s]) => bdc(i, spots[i][0], spots[i][1], s) + (k.bang ? text(spots[i][0] + 16, spots[i][1] - 10, '!', { size: 14 }) : '') + (s > 26 ? burst(spots[i][0], spots[i][1], 19, 24, 8) : '')).join('');
        return {
          dy: k.dy || 0, sy: k.sy, dx: k.shake || 0, glint: k.glint, tilt: k.shake ? 3 : 0,
          mouthShape: k.smile ? 'smile' : 'o', mouth: k.mouth,
          L: [[78, 102], [56, 120], [76, 140]],
          R: [[120, 102], [146, 116], k.hand],
          over: mega(k.mx, k.my, k.a, 1.25),
          top: arcs + pops,
        };
      }),
    });
  }

  // 2) HUDDLE — arms wide, sweep the 4 badges in, group squeeze, release.
  {
    // x of left pair / right pair, arm spread
    const K = [
      { lx: 8, rx: 166, hl: [34, 82], hr: [164, 82], sy: 1.03, mouth: 5 },
      { lx: 8, rx: 166, hl: [28, 76], hr: [170, 76], sy: 1.05, mouth: 6, lift: 3 },
      { lx: 18, rx: 156, hl: [32, 100], hr: [166, 100], mouth: 4 },
      { lx: 28, rx: 146, hl: [40, 112], hr: [158, 112], mouth: 3, mot: true },
      { lx: 36, rx: 138, hl: [50, 116], hr: [148, 116], sy: .96, dy: 2, smile: true },
      { lx: 40, rx: 134, hl: [54, 118], hr: [144, 118], sy: .94, dy: 3, smile: true, love: 1 },
      { lx: 40, rx: 134, hl: [54, 118], hr: [144, 118], sy: .94, dy: 3, smile: true, love: 2 },
      { lx: 38, rx: 136, hl: [52, 116], hr: [146, 116], sy: .97, dy: 1, smile: true, love: 3 },
      { lx: 32, rx: 142, hl: [44, 108], hr: [154, 108], mouth: 3, smile: true },
      { lx: 22, rx: 152, hl: [36, 96], hr: [162, 96], mouth: 4 },
    ];
    ZRO.define('huddle', {
      label: 'Huddle up', cat: 'swarm', fps: 8, still: 5,
      frames: () => K.map((k, f) => {
        const bob = (i) => (k.love && i % 2 === f % 2 ? -2 : 0);
        const badges = bd(0, k.lx, 78 + bob(0)) + bd(1, k.lx + 4, 126 + bob(1)) + bd(2, k.rx, 78 + bob(2)) + bd(3, k.rx - 4, 126 + bob(3));
        return {
          dy: k.dy || 0, sy: k.sy, lift: k.lift || 0,
          mouthShape: k.smile ? 'grin' : 'o', mouth: k.mouth || 3, blush: !!k.love,
          L: la(k.hl[0], k.hl[1] - (k.dy || 0), 56, 92), R: ra(k.hr[0], k.hr[1] - (k.dy || 0), 142, 92),
          mid: badges,
          top: (k.mot ? motion(20, 110, 10, 'left') + motion(180, 110, 10, 'right') : '') +
            (k.love ? heart(99 + (k.love - 2) * 4, 30 - k.love * 3, .9) + (k.love > 1 ? sparkle(70, 40, 4) + sparkle(130, 36, 4) : '') : ''),
        };
      }),
    });
  }

  // 3) RECEIVE-REPLY — envelope flies in, lands in hand, opens, letter pops with a check.
  {
    const env = (x, y, rot, s, open, rise) => {
      const w = 34, h = 22;
      let g = '';
      if (open) g += `<path d="M${-w / 2} ${-h / 2} L0 ${-h / 2 - 14} L${w / 2} ${-h / 2} Z" fill="${PAPER}" stroke="${INK}" stroke-width="2.8" stroke-linejoin="round"/>`;
      if (rise) g += rect(-12, -h / 2 - rise, 24, 26, { r: 2, w: 2.4 }) + agent(-9, -h / 2 - rise + 3, 'C', '#ff9a5a', 11) + chk(6, -h / 2 - rise + 10, 4, GREEN, 2.6) + path(`M-8 ${n(-h / 2 - rise + 19)} h16`, { w: 2 });
      g += rect(-w / 2, -h / 2, w, h, { r: 2.5, w: 3 });
      g += open ? path(`M${-w / 2 + 1} ${h / 2 - 1} L0 2 L${w / 2 - 1} ${h / 2 - 1}`, { w: 2.4 }) : path(`M${-w / 2 + 1} ${-h / 2 + 1} L0 3 L${w / 2 - 1} ${-h / 2 + 1}`, { w: 2.6 });
      return G(x, y, rot, s, g);
    };
    const K = [
      { e: [180, 18, -24, .8], tilt: 0, hand: [134, 140] },
      { e: [168, 34, -14, .9], tilt: 2, hand: [136, 136], mot: true },
      { e: [158, 62, 4, 1], tilt: 5, hand: [142, 128], mot: true, mouth: 4 },
      { e: [150, 96, 8, 1], tilt: 7, hand: [146, 122], mot: true, mouth: 5 },
      { e: [146, 118, 0, 1.06], tilt: 8, hand: [146, 132], land: true, mouth: 6, dy: 2 },
      { e: [146, 110, -3, 1], tilt: 6, hand: [146, 124], mouth: 3 },
      { e: [146, 110, -3, 1], tilt: 6, hand: [146, 124], mouth: 3 },
      { e: [146, 110, 0, 1], tilt: 5, hand: [146, 124], open: true, mouth: 4 },
      { e: [146, 110, 0, 1], tilt: 4, hand: [146, 124], open: true, rise: 14, mouth: 5 },
      { e: [146, 110, 0, 1], tilt: 3, hand: [146, 124], open: true, rise: 24, smile: true, spark: true, lift: 3 },
      { e: [146, 110, 0, 1], tilt: 3, hand: [146, 124], open: true, rise: 22, smile: true, spark2: true },
      { e: [146, 110, 0, 1], tilt: 3, hand: [146, 124], open: true, rise: 22, smile: true, glint: true },
    ];
    ZRO.define('receive-reply', {
      label: 'Got a reply', cat: 'swarm', fps: 8, still: 9,
      frames: () => K.map((k) => {
        const [ex, ey, er, es] = k.e;
        return {
          tilt: k.tilt, dy: k.dy || 0, lift: k.lift || 0, glint: k.glint,
          mouthShape: k.smile ? 'grin' : 'o', mouth: k.mouth || 2.5,
          R: [[120, 102], [k.hand[0] + 2, k.hand[1] - 4], [k.hand[0], k.hand[1] - (k.dy || 0)]],
          L: [[78, 102], [62, 122], [74, 142]],
          over: env(ex, ey - (k.land ? 2 : 0), er, es, k.open, k.rise) + (k.land ? burst(146, 122, 22, 28, 6, 10) : '') +
            (k.spark ? sparkle(170, 70, 5) + sparkle(124, 72, 4) : '') + (k.spark2 ? sparkle(174, 80, 4) + sparkle(120, 66, 5) : ''),
          top: k.mot ? G(ex + 18, ey - 14, -50, 1, motion(0, 0, 12, 'right')) : '',
        };
      }),
    });
  }

  // 4) HIGH-FIVE — wind-up, swing, slap with Claude's badge hand, impact star.
  {
    const K = [
      { h: [134, 142], b: [160, 6], bh: [184, 58], mouth: 3 },
      { h: [148, 146], b: [160, 4], bh: [186, 54], dy: 2, sy: .96, mouth: 2, tilt: 4 },
      { h: [152, 92], b: [160, 6], bh: [176, 66], mot: true, sy: 1.03, mouth: 5, tilt: -2 },
      { h: [154, 70], b: [160, 6], bh: [167, 60], hit: true, mouth: 7, tilt: -6, dy: -1 },
      { h: [154, 70], b: [160, 8], bh: [167, 60], hit2: true, mouth: 6, tilt: -6, grin: true },
      { h: [152, 76], b: [162, 2], bh: [176, 52], grin: true, tilt: -4, spark: true },
      { h: [148, 96], b: [160, 4], bh: [182, 54], grin: true, tilt: -2 },
      { h: [138, 128], b: [160, 6], bh: [184, 58], grin: true, glint: true },
      { h: [134, 140], b: [160, 8], bh: [184, 60], mouth: 3, smile: true },
      { h: [134, 142], b: [160, 6], bh: [184, 58], mouth: 3, smile: true },
    ];
    ZRO.define('high-five', {
      label: 'High five', cat: 'swarm', fps: 10, still: 3,
      frames: () => K.map((k) => ({
        dy: k.dy || 0, sy: k.sy, tilt: k.tilt || 0, glint: k.glint,
        mouthShape: k.grin ? 'grin' : k.smile ? 'smile' : 'o', mouth: k.mouth || 3,
        R: ra(k.h[0], k.h[1] - (k.dy || 0), k.h[1] > 120 ? 140 : 150, k.h[1] > 120 ? 124 : 104),
        L: [[78, 102], [64, 124], [68, 146]],
        top: tube(`M${k.b[0] + 14} ${k.b[1] + 26} Q${k.b[0] + 14} ${k.b[1] + 46} ${k.bh[0]} ${k.bh[1]}`, 5) +
          `<circle cx="${k.bh[0]}" cy="${k.bh[1]}" r="6" fill="${PAPER}" stroke="${INK}" stroke-width="3"/>` + bd(1, k.b[0], k.b[1], 28) +
          (k.mot ? G(k.h[0] - 4, k.h[1] + 12, 50, 1, motion(0, 0, 14, 'down')) : '') +
          (k.hit ? star(160, 64, 15) + burst(160, 64, 18, 27, 10) : '') + (k.hit2 ? star(160, 64, 10) + burst(160, 64, 16, 22, 10, 18) : '') +
          (k.spark ? sparkle(140, 46, 5) + sparkle(186, 72, 4) : ''),
      })),
    });
  }

  // 5) FIST-BUMP — pull back, punch, knuckles meet Grok's fist, both blow up.
  {
    const K = [
      { h: [132, 142], bf: [150, 116], mouth: 3 },
      { h: [124, 122], e: [140, 130], bf: [152, 116], dy: 1, sy: .97, mouth: 2, tilt: 3, lean: -2 },
      { h: [136, 114], e: [132, 122], bf: [154, 114], mot: true, mouth: 5, lean: 2 },
      { h: [141, 112], e: [134, 116], bf: [155, 112], hit: true, mouth: 6, lean: 3, sy: .98 },
      { h: [141, 112], e: [134, 116], bf: [155, 112], hit2: true, mouth: 6, lean: 3, grin: true },
      { h: [130, 106], e: [138, 116], bf: [162, 104], boom: true, grin: true, lean: 0 },
      { h: [126, 100], e: [140, 112], bf: [166, 98], boom2: true, grin: true },
      { h: [130, 128], bf: [154, 116], smile: true, glint: true },
      { h: [132, 140], bf: [150, 116], smile: true, mouth: 3 },
      { h: [132, 142], bf: [150, 116], mouth: 3 },
    ];
    ZRO.define('fist-bump', {
      label: 'Fist bump', cat: 'swarm', fps: 10, still: 3,
      frames: () => K.map((k) => ({
        dy: k.dy || 0, sy: k.sy, rot: k.lean || 0, tilt: k.tilt || 0, glint: k.glint,
        mouthShape: k.grin ? 'grin' : k.smile ? 'smile' : 'o', mouth: k.mouth || 3,
        R: ra(k.h[0], k.h[1] - (k.dy || 0), k.e?.[0], k.e?.[1]),
        L: [[78, 102], [64, 124], [70, 144]],
        over: k.boom ? burst(k.h[0], k.h[1], 9, 15, 5, -100) : k.boom2 ? burst(k.h[0], k.h[1], 10, 17, 5, -90) : '',
        top: bd(2, 160, 82, 30) + tube(`M164 112 Q160 118 ${k.bf[0]} ${k.bf[1]}`, 5) +
          `<circle cx="${k.bf[0]}" cy="${k.bf[1]}" r="6.5" fill="${PAPER}" stroke="${INK}" stroke-width="3.2"/>` +
          (k.mot ? motion(124, 112, 12, 'left') : '') +
          (k.hit ? star(148, 96, 10) + burst(148, 112, 14, 22, 8, 22) : '') + (k.hit2 ? burst(148, 112, 16, 26, 8) : '') +
          (k.boom ? burst(k.bf[0], k.bf[1], 9, 15, 5, -80) : '') + (k.boom2 ? burst(k.bf[0], k.bf[1], 10, 17, 5, -90) + sparkle(150, 70, 5) : ''),
      })),
    });
  }

  // 6) CONDUCTING — baton beats a 4/4 pattern, notes float up on the beats.
  {
    // hand, baton angle, beat accent
    const K = [
      { h: [150, 66], a: -70, tilt: -3 },
      { h: [144, 124], a: -20, beat: true, dy: 2, tilt: 3, lh: [58, 112] },
      { h: [148, 108], a: -40, tilt: 2 },
      { h: [118, 104], a: -110, beat: true, tilt: -5, dy: 1, lh: [50, 94] },
      { h: [126, 96], a: -90, tilt: -4 },
      { h: [164, 102], a: -10, beat: true, tilt: 5, dy: 1, lh: [58, 112] },
      { h: [158, 90], a: -35, tilt: 4 },
      { h: [152, 62], a: -75, beat: true, tilt: -2, lift: 2, lh: [46, 86] },
      { h: [152, 58], a: -78, tilt: -2, lift: 2, lh: [46, 84] },
      { h: [150, 70], a: -60, tilt: 0 },
    ];
    ZRO.define('conducting', {
      label: 'Conducting', cat: 'swarm', fps: 9, still: 7,
      frames: () => K.map((k, f) => {
        const tip = [k.h[0] + 30 * Math.cos(rad(k.a)), k.h[1] + 30 * Math.sin(rad(k.a))];
        const notes = [0, 1, 2].map((i) => { const ph = (f + i * 3) % 9; return G(20 + i * 22, 70 - ph * 6, (ph % 2 ? 8 : -8), 1, note(0, 0, i === 1), 1 - ph / 10); }).join('');
        const lh = k.lh || [54, 102];
        return {
          dy: k.dy || 0, lift: k.lift || 0, tilt: k.tilt, mouthShape: k.beat ? 'o' : 'smile', mouth: k.beat ? 4 : 3,
          R: ra(k.h[0], k.h[1] - (k.dy || 0)), L: la(lh[0], lh[1] - (k.dy || 0), 56, 120),
          over: path(`M${n(k.h[0])} ${n(k.h[1])} L${n(tip[0])} ${n(tip[1])}`, { w: 3.4 }) + `<circle cx="${n(tip[0])}" cy="${n(tip[1])}" r="2" fill="${INK}"/>` +
            (k.beat ? burst(tip[0], tip[1], 6, 11, 4, 45) : ''),
          top: notes,
        };
      }),
    });
  }

  // 7) WHISTLE — whistle to lips, big inhale, TWEET burst while pointing.
  {
    const whis = (x, y) => rect(x, y - 4, 16, 9, { r: 2.5, w: 2.6, fill: GOLD }) + circle(x + 15, y + 3, 5, { w: 2.6, fill: GOLD }) + `<circle cx="${x + 15}" cy="${y + 3}" r="1.6" fill="${INK}"/>`;
    const K = [
      { wh: null, lh: [66, 146], rh: [132, 146] },
      { wh: [104, 88], lh: [108, 100], rh: [132, 146], mouth: 2 },
      { wh: [104, 84], lh: [108, 96], rh: [140, 134], sy: 1.04, dy: -2, blush: true, brows: 'up' },
      { wh: [104, 84], lh: [108, 96], rh: [160, 92], sy: .97, dy: 1, blow: 1 },
      { wh: [104, 84], lh: [108, 96], rh: [164, 88], sy: .97, dy: 1, blow: 2, shake: 1 },
      { wh: [104, 84], lh: [108, 96], rh: [162, 90], sy: .98, dy: 1, blow: 1, shake: -1 },
      { wh: [104, 84], lh: [108, 96], rh: [162, 90], blow: 3 },
      { wh: [104, 90], lh: [104, 104], rh: [146, 120], mouth: 3, smile: true },
      { wh: null, lh: [70, 142], rh: [134, 144], smile: true },
      { wh: null, lh: [66, 146], rh: [132, 146], glint: true },
    ];
    ZRO.define('whistle', {
      label: 'Whistle', cat: 'swarm', fps: 8, still: 4,
      frames: () => K.map((k) => {
        const d = k.dy || 0, w = k.wh ? [k.wh[0], k.wh[1] + d] : [100, 112];
        return {
          dy: d, sy: k.sy, dx: k.shake || 0, blush: k.blush || !!k.blow, brows: k.brows || (k.blow ? 'angry' : undefined), glint: k.glint,
          mouthShape: k.smile ? 'smile' : 'o', mouth: k.blow ? 2 : k.mouth || 3, mouthW: k.blow ? 3 : 5,
          L: la(k.lh[0], k.lh[1], k.wh ? 82 : undefined, k.wh ? 124 : undefined), R: ra(k.rh[0], k.rh[1]),
          over: path(`M92 ${n(96 + d)} Q${n(w[0] - 4)} ${n(w[1] + 16)} ${n(w[0] + 2)} ${n(w[1] + 4)}`, { w: 1.8 }) + whis(w[0], w[1]) +
            (k.blow ? burst(w[0] + 24, w[1] + 2, 6 + k.blow * 2, 14 + k.blow * 4, 7, -60) : ''),
          top: k.blow ? text(150, 50 - (k.blow === 2 ? 4 : 0), 'TWEET!', { size: k.blow === 2 ? 24 : 20, rot: -8 }) : '',
        };
      }),
    });
  }

  // 8) JUGGLING-TASKS — three agent task cards in a shower pattern over his head.
  {
    const P = [[140, 118], [154, 80], [148, 46], [128, 22], [100, 14], [72, 22], [54, 46], [48, 82], [58, 116], [78, 128], [100, 132], [120, 128]];
    ZRO.define('juggling-tasks', {
      label: 'Juggling tasks', cat: 'swarm', fps: 10, still: 1,
      frames: () => Array.from({ length: 12 }, (_, f) => {
        const ph = f % 4;
        const rh = ph === 0 ? [140, 124] : ph === 1 ? [148, 108] : [140, 118];
        const lh = ph === 0 ? [58, 120] : ph === 1 ? [70, 116] : [58, 114];
        const cards = [0, 1, 2].map((i) => { const j = (f + i * 4) % 12; return G(P[j][0], P[j][1], j * 30, 1, card(AG[i + 1][1])); }).join('');
        const top = P[(f + 8) % 12];
        return {
          dy: ph === 0 ? 1 : 0, tilt: (top[0] - 99) / 8, mouthShape: f % 6 < 3 ? 'tongue' : 'o', mouth: 2.5,
          R: ra(rh[0], rh[1], 146, 124), L: la(lh[0], lh[1], 52, 124),
          top: cards + (ph === 1 ? motion(152, 98, 9, 'up') : ''),
        };
      }),
    });
  }

  // 9) SPINNING-PLATES — two plates on sticks in his hands, a third on a pole starts to tip.
  {
    const plate = (x, y, t, spin, c) => G(x, y, t, 1, `<ellipse cx="0" cy="0" rx="17" ry="5.5" fill="${c}" stroke="${INK}" stroke-width="3"/><ellipse cx="0" cy="-.5" rx="8" ry="2.4" fill="none" stroke="${INK}" stroke-width="1.8"/>` +
      `<circle cx="${n(14 * Math.cos(rad(spin)))}" cy="${n(4 * Math.sin(rad(spin)))}" r="2" fill="${INK}"/>`);
    const T3 = [4, -5, 8, -11, 15, -19, 22, -12, 7, -3];
    ZRO.define('spinning-plates', {
      label: 'Spinning plates', cat: 'swarm', fps: 10, still: 6,
      frames: () => T3.map((t3, f) => {
        const w1 = [-5, 0, 5, 0][f % 4], w2 = [0, 5, 0, -5][f % 4], panic = Math.abs(t3) > 14;
        const lh = [56 + (f % 2 ? 2 : 0), 92], rh = [142 - (f % 2 ? 0 : 2), 92];
        const t1 = [lh[0] - 2 + w1 / 2, 32], t2 = [rh[0] + 2 + w2 / 2, 32], pole = [178 + t3 / 4, 74];
        return {
          rot: panic ? (t3 > 0 ? 3 : -3) : 0, tilt: panic ? 10 : (f % 2 ? 3 : -3),
          shades: panic ? 'up' : 'on', eyes: 'wide', brows: panic ? 'up' : undefined, mouthShape: panic ? 'wavy' : 'o', mouth: 3,
          L: la(lh[0], lh[1], 54, 120), R: ra(rh[0], rh[1], 144, 120),
          over: path(`M${lh[0]} ${lh[1]} L${n(t1[0])} ${t1[1]}`, { w: 3 }) + path(`M${rh[0]} ${rh[1]} L${n(t2[0])} ${t2[1]}`, { w: 3 }) +
            plate(t1[0], t1[1], w1, f * 70, SKY) + plate(t2[0], t2[1], w2, f * 70 + 120, PINK) +
            arc(t1[0], t1[1], 22, 200, 250, { w: 2 }) + arc(t2[0], t2[1], 22, 290, 340, { w: 2 }),
          top: path(`M178 186 L${n(pole[0])} ${pole[1]}`, { w: 3 }) + plate(pole[0], pole[1], t3, f * 60, GOLD) +
            (panic ? sweat(124, 58, 1) + sweat(80, 60, .8) + text(178, 52, '!', { size: 18 }) : arc(pole[0], pole[1], 22, 200, 250, { w: 2 })),
        };
      }),
    });
  }

  // 10) HANDING-OUT — deals task cards from a deck to each agent in turn.
  {
    const B = [[124, 6], [164, 28], [166, 80], [160, 132]];
    const dest = B.map(([x, y]) => [x - 4, y + 32]);
    const frames = [];
    for (let i = 0; i < 4; i++) {
      const t = dest[i];
      frames.push({ i, step: 0 }, { i, step: 1, fly: [(118 + t[0]) / 2 + 6, (108 + t[1]) / 2] }, { i, step: 2 });
    }
    ZRO.define('handing-out', {
      label: 'Handing out tasks', cat: 'swarm', fps: 8, still: 4,
      frames: () => frames.map((k) => {
        const t = dest[k.i];
        const dir = Math.atan2(t[1] - 108, t[0] - 118);
        const rh = k.step === 0 ? [96, 116] : k.step === 1 ? [118 + Math.cos(dir) * 30, 108 + Math.sin(dir) * 30] : [112 + Math.cos(dir) * 18, 112 + Math.sin(dir) * 18];
        const landed = (j) => j < k.i || (j === k.i && k.step === 2);
        const piles = dest.map((d, j) => (landed(j) ? G(d[0], d[1], -12 + j * 6, .7, card(AG[j][1])) : '')).join('');
        const badges = B.map(([x, y], j) => bd(j, x, y - (j === k.i && k.step === 2 ? 4 : 0), 28)).join('');
        return {
          tilt: (k.i - 1.5) * 4, dy: k.step === 0 ? 1 : 0, mouthShape: k.step === 1 ? 'o' : 'smile', mouth: k.step === 1 ? 4 : 3,
          L: [[78, 102], [66, 126], [88, 126]], R: ra(rh[0], rh[1], k.step === 0 ? 118 : undefined, k.step === 0 ? 126 : undefined),
          over: G(88, 120, -10, .9, card(PAPER) + `<g transform="translate(-2 -2)">${card(PAPER)}</g>`) +
            (k.step === 0 ? G(rh[0], rh[1] - 8, -14, .8, card(AG[k.i][1])) : ''),
          top: piles + badges + (k.fly ? G(k.fly[0], k.fly[1], dir * 57 + 90, 1, card(AG[k.i][1])) + G(k.fly[0] - Math.cos(dir) * 18, k.fly[1] - Math.sin(dir) * 18, dir * 57, 1, motion(0, 0, 10, 'left')) : '') +
            (k.step === 2 ? sparkle(t[0] + 14, t[1] - 4, 4) : ''),
        };
      }),
    });
  }

  // 11) CHECKLIST — clipboard, pen ticks each line, satisfied nod.
  {
    const ys = [122, 138, 154];
    const hand = (x, y) => `<circle cx="${n(x)}" cy="${n(y)}" r="6.5" fill="${PAPER}" stroke="${INK}" stroke-width="3.5"/>`;
    const K = [
      { pen: 0, ticks: 0 }, { pen: 0, ticks: 1, flick: true }, { pen: 0, ticks: 1, hold: true },
      { pen: 1, ticks: 1 }, { pen: 1, ticks: 2, flick: true }, { pen: 1, ticks: 2, hold: true },
      { pen: 2, ticks: 2 }, { pen: 2, ticks: 3, flick: true },
      { pen: -1, ticks: 3, done: true, lift: 3 }, { pen: -1, ticks: 3, done: true, glint: true }, { pen: -1, ticks: 3, done: true, glint: true },
      { pen: -2, ticks: 0 },
    ];
    ZRO.define('checklist', {
      label: 'Checklist', cat: 'swarm', fps: 8, still: 8,
      frames: () => K.map((k) => {
        const y = k.pen >= 0 ? ys[k.pen] : 0;
        const tip = k.pen >= 0 ? (k.flick ? [86, y - 8] : [78, y - 2]) : null;
        const rh = k.pen >= 0 ? [tip[0] + 14, tip[1] + 12] : k.pen === -1 ? [146, 92] : [138, 132];
        const lines = ys.map((yy, i) => rect(72, yy - 7, 11, 11, { r: 2, w: 2.4 }) + path(`M89 ${yy - 2} h28`, { w: 2.8 }) + (i < k.ticks ? chk(78, yy - 3, 5, GREEN, 3.6) : '')).join('');
        const pen = k.pen >= 0 ? path(`M${n(rh[0] + 6)} ${n(rh[1] + 6)} L${n(tip[0])} ${n(tip[1])}`, { w: 4.4 }) + path(`M${n(rh[0] + 6)} ${n(rh[1] + 6)} L${n(tip[0] + 4)} ${n(tip[1] + 4)}`, { w: 2, stroke: RED })
          : G(rh[0], rh[1], 20, 1, path('M0 4 L0 -18', { w: 4.4 }));
        return {
          hy: k.done ? 75 : 79, tilt: k.done ? -3 : 6, lift: k.lift || 0, mouthShape: k.done ? 'grin' : 'flat', mouth: 3, mouthW: k.done ? 5 : 3, glint: k.glint,
          L: [[78, 102], [52, 134], [68, 164]], R: ra(rh[0], rh[1], k.pen >= 0 ? 140 : undefined, k.pen >= 0 ? 140 : undefined),
          over: rect(64, 104, 60, 66, { r: 4, w: 3.2 }) + rect(84, 99, 20, 9, { r: 2, w: 2.4, fill: GOLD }) + lines + hand(68, 164) +
            (k.pen >= 0 ? pen + hand(rh[0], rh[1]) : '') + (k.pen === -1 ? pen : '') +
            (k.flick ? motion(tip[0] + 2, tip[1] - 6, 7, 'up') : '') + (k.done ? sparkle(160, 70, 5) + sparkle(134, 58, 4) + sparkle(56, 92, 4) : ''),
        };
      }),
    });
  }

  // 12) POINTING-BOARD — pointer taps a kanban card; it hops to the next column.
  {
    const X0 = 8, CW = 28, cx = (c) => X0 + CW * c + CW / 2;
    const board = (mv) => rect(X0, 6, CW * 3, 60, { r: 4, w: 3 }) + path(`M${X0 + CW} 8 V64 M${X0 + CW * 2} 8 V64`, { w: 2 }) +
      [RED, GOLD, GREEN].map((c, i) => `<rect x="${X0 + CW * i + 4}" y="10" width="${CW - 8}" height="6" rx="2" fill="${c}"/>`).join('') +
      [0, 1, 2].map((c) => rect(cx(c) - 10, 21, 20, 12, { r: 2, w: 2.2 })).join('') + mv;
    const mcard = (c, dy = 0, s = 1) => G(cx(c), 46 + dy, 0, s, rect(-10, -6, 20, 12, { r: 2, w: 2.6, fill: SKY }));
    const K = [
      { mc: 0, tip: [cx(0) + 6, 58] },
      { mc: 0, tip: [cx(0) + 4, 50], tap: true, mouth: 4 },
      { mc: 0.5, tip: [cx(0) + 10, 58] },
      { mc: 1, tip: [cx(1) + 6, 58] },
      { mc: 1, tip: [cx(1) + 4, 50], tap: true, mouth: 4 },
      { mc: 1.5, tip: [cx(1) + 10, 58] },
      { mc: 2, tip: [cx(2) + 8, 60], done: true },
      { mc: 2, tip: [cx(2) + 8, 60], done: true, glint: true },
      { mc: 2, tip: [cx(2) + 8, 60], done: true, glint: true },
      { mc: -1, tip: [cx(0) + 8, 62] },
    ];
    ZRO.define('pointing-board', {
      label: 'Kanban board', cat: 'swarm', fps: 8, still: 4,
      frames: () => K.map((k) => {
        const lh = [56, 96 + (k.tap ? -2 : 0)];
        let mv;
        if (k.mc === -1) mv = mcard(0, 0, .7);
        else if (k.mc % 1) mv = mcard(k.mc, -4, 1.1) + motion(cx(k.mc) - 14, 42, 8, 'left');
        else mv = mcard(k.mc, 0, k.done ? 1.1 : 1);
        return {
          tilt: -7, hx: 97, mouthShape: k.done ? 'grin' : 'o', mouth: k.mouth || 3, glint: k.glint, dy: k.tap ? 1 : 0,
          L: la(lh[0], lh[1], 58, 118), R: [[120, 102], [138, 118], [122, 136]],
          over: path(`M${lh[0] + 2} ${lh[1] + 3} L${n(k.tip[0])} ${n(k.tip[1])}`, { w: 3.4 }) + `<circle cx="${n(k.tip[0])}" cy="${n(k.tip[1])}" r="2.4" fill="${RED}" stroke="${INK}" stroke-width="1.5"/>`,
          top: board(mv) + (k.tap ? burst(k.tip[0], k.tip[1], 5, 10, 5, -10) : '') + (k.done ? sparkle(cx(2) + 14, 76, 4) + sparkle(96, 34, 4) : ''),
        };
      }),
    });
  }

  // 13) CHEER-CREW — pom-pom jumps; Neon and GPT bounce along.
  {
    const pom = (x, y, c) => { let s = ''; for (let i = 0; i < 7; i++) { const a = rad(i * 51); s += `<circle cx="${n(x + Math.cos(a) * 6)}" cy="${n(y + Math.sin(a) * 6)}" r="5.5" fill="${c}" stroke="${INK}" stroke-width="2"/>`; } return s + `<circle cx="${x}" cy="${y}" r="5" fill="${c}"/>`; };
    const K = [
      { l: [62, 132], r: [136, 132], sy: .92, dy: 3, mouth: 2, b: [4, 0] },
      { l: [52, 62], r: [146, 62], lift: 12, sy: 1.06, b: [0, 4], mot: true },
      { l: [56, 52], r: [142, 52], lift: 20, grin: true, b: [0, 8], spark: true },
      { l: [58, 60], r: [140, 60], lift: 9, grin: true, b: [4, 4] },
      { l: [60, 128], r: [138, 128], sy: .92, dy: 3, grin: true, b: [8, 0] },
      { l: [52, 56], r: [154, 108], grin: true, b: [4, 0], tilt: -6 },
      { l: [44, 108], r: [146, 56], grin: true, b: [0, 4], tilt: 6 },
      { l: [52, 56], r: [154, 108], grin: true, b: [4, 0], tilt: -6 },
      { l: [44, 108], r: [146, 56], grin: true, b: [0, 4], tilt: 6, spark: true },
      { l: [60, 120], r: [138, 120], dy: 1, mouth: 3, b: [0, 0] },
    ];
    ZRO.define('cheer-crew', {
      label: 'Cheer the crew', cat: 'swarm', fps: 10, still: 2,
      frames: () => K.map((k) => {
        const d = k.dy || 0;
        return {
          dy: d, lift: k.lift || 0, sy: k.sy, tilt: k.tilt || 0, mouthShape: k.grin ? 'grin' : 'o', mouth: k.mouth || 4,
          L: la(k.l[0], k.l[1] - d), R: ra(k.r[0], k.r[1] - d),
          over: pom(k.l[0], k.l[1], GOLD) + pom(k.r[0], k.r[1], PINK),
          top: bd(0, 10, 150 - k.b[0], 24) + bd(3, 166, 150 - k.b[1], 24) +
            (k.mot ? motion(84, 186, 8, 'down') + motion(114, 186, 8, 'down') : '') + (k.spark ? sparkle(30, 30, 5) + sparkle(170, 26, 5) + star(99, 22, 6) : ''),
        };
      }),
    });
  }

  // 14) ROLL-CALL — clipboard; each agent lights up and raises a hand as called, gets a tick.
  {
    const BX = [10, 50, 124, 164], BY = 14;
    const frames = [];
    for (let i = 0; i < 4; i++) frames.push({ call: i, done: i }, { call: -1, done: i + 1, tick: i });
    frames.push({ call: -1, done: 4, all: true }, { call: -1, done: 4, all: true, glint: true }, { call: -1, done: 4, all: true, glint: true }, { call: -1, done: 0 });
    ZRO.define('roll-call', {
      label: 'Roll call', cat: 'swarm', fps: 6, still: 2,
      frames: () => frames.map((k) => {
        const look = k.call >= 0 ? k.call : k.tick ?? 1.5;
        const badges = BX.map((x, j) => {
          const on = j === k.call, y = BY - (on ? 6 : 0);
          return (on ? ring(x + 13, y + 13, 19, AG[j][1], 4) + tube(`M${x + 24} ${y + 14} Q${x + 34} ${y + 8} ${x + 32} ${y - 4}`, 4) + `<circle cx="${x + 32}" cy="${y - 4}" r="4.5" fill="${PAPER}" stroke="${INK}" stroke-width="2.5"/>` : '') +
            bd(j, x, y, 26) + (j < k.done ? bigChk(x + 13, y + 38, 5) : '') + (k.all ? sparkle(x + 30, y - 2, 3) : '');
        }).join('');
        const rows = [0, 1, 2, 3].map((j) => path(`M60 ${118 + j * 8} h14`, { w: 2 }) + (j < k.done ? chk(80, 118 + j * 8, 2.6, GREEN, 2.4) : '')).join('');
        const pen = k.tick != null ? [86, 116 + k.tick * 8] : [94, 128];
        return {
          tilt: (look - 1.5) * 6, mouthShape: k.call >= 0 ? 'o' : k.all ? 'grin' : 'smile', mouth: k.call >= 0 ? 5 : 3, glint: k.glint, dy: k.tick != null ? 1 : 0,
          L: [[78, 102], [56, 128], [62, 146]], R: ra(pen[0], pen[1], 130, 132),
          over: rect(54, 106, 34, 42, { r: 3, w: 3 }) + rect(64, 102, 14, 7, { r: 2, w: 2, fill: GOLD }) + rows +
            G(pen[0], pen[1], 30, 1, path('M0 4 L0 -16', { w: 4 })) + (k.tick != null ? motion(96, 110, 6, 'up') : ''),
          top: badges,
        };
      }),
    });
  }

  // 15) ROUND-ROBIN — an arrow circles the crew; whoever it points at pops up.
  {
    const C = [99, 84], R0 = 72, ang = [-135, -45, 45, 135];
    const pos = ang.map((a) => [C[0] + R0 * Math.cos(rad(a)), C[1] + R0 * Math.sin(rad(a))]);
    ZRO.define('round-robin', {
      label: 'Round robin', cat: 'swarm', fps: 8, still: 3,
      frames: () => Array.from({ length: 12 }, (_, f) => {
        const a = -135 + f * 30, on = f % 3 === 0 ? f / 3 : -1;
        const tip = [C[0] + R0 * Math.cos(rad(a)), C[1] + R0 * Math.sin(rad(a))];
        const head = G(tip[0], tip[1], a + 90, 1, `<path d="M-2 -9 L10 0 L-2 9 Z" fill="${GOLD}" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>`);
        const badges = pos.map((p, j) => (j === on ? burst(p[0], p[1], 21, 27, 8) + bdc(j, p[0], p[1], 34) : bdc(j, p[0], p[1], 26))).join('');
        const fh = [140 + 5 * Math.cos(rad(f * 90)), 66 + 5 * Math.sin(rad(f * 90))];
        return {
          tilt: Math.max(-10, Math.min(10, (tip[0] - 99) / 7)), mouthShape: on >= 0 ? 'o' : 'smile', mouth: on >= 0 ? 4 : 3, dy: on >= 0 ? 1 : 0,
          L: [[78, 102], [60, 124], [76, 138]], R: ra(fh[0], fh[1], 146, 96),
          back: `<circle cx="${C[0]}" cy="${C[1]}" r="${R0}" fill="none" stroke="${INK}" stroke-width="2.4" stroke-dasharray="5 6" opacity=".45"/>`,
          over: path(`M${n(fh[0])} ${n(fh[1] - 5)} v-10`, { w: 5 }) + path(`M${n(fh[0])} ${n(fh[1] - 5)} v-10`, { w: 2, stroke: PAPER }),
          top: arc(C[0], C[1], R0, a - 50, a - 4, { w: 9 }) + arc(C[0], C[1], R0, a - 50, a - 4, { w: 4.5, stroke: GOLD }) + head + badges,
        };
      }),
    });
  }

  // 16) ESCALATE — throws the ticket up; an arrow climbs to the YOU tag, which pings.
  {
    const AX = 166;
    const K = [
      { h: [138, 122], brows: 'sad', mouth: 'frown', tk: true },
      { h: [140, 118], brows: 'sad', mouth: 'flat', tk: true, tilt: 6 },
      { h: [142, 136], sy: .95, dy: 3, mouth: 'flat', tk: true },
      { h: [150, 70], sy: 1.05, top: 120, mot: true, mouth: 'o' },
      { h: [152, 64], top: 80, mot: true, mouth: 'o' },
      { h: [152, 62], top: 40, mouth: 'o', brows: 'up' },
      { h: [152, 62], top: 40, ping: 2, mouth: 'smile', brows: 'up' },
      { h: [152, 64], top: 40, ping: 1, mouth: 'smile' },
      { h: [150, 66], top: 40, mouth: 'smile', glint: true },
      { h: [150, 66], top: 40, mouth: 'smile', glint: true },
      { h: [140, 110], top: 40, fade: true, mouth: 'smile' },
      { h: [136, 130], mouth: 'flat' },
    ];
    ZRO.define('escalate', {
      label: 'Escalate to you', cat: 'swarm', fps: 8, still: 6,
      frames: () => K.map((k) => {
        const d = k.dy || 0;
        const arrow = k.top ? `<g${k.fade ? ' opacity=".35"' : ''}>${fatPath(`M${AX} 150 V${k.top + 12}`, RED, 7)}<path d="M${AX - 12} ${k.top + 14} L${AX} ${k.top} L${AX + 12} ${k.top + 14} Z" fill="${RED}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/></g>` : '';
        const tagS = k.ping === 2 ? 1.15 : 1;
        return {
          dy: d, sy: k.sy, tilt: k.tilt || -4, brows: k.brows, mouthShape: k.mouth, mouth: 4, glint: k.glint,
          L: [[78, 102], [64, 124], [70, 144]], R: ra(k.h[0], k.h[1] - d),
          over: k.tk ? G(k.h[0] + 2, k.h[1] - d - 10, 10, .75, card(RED)) : (k.top && !k.fade && k.h[1] < 80 ? path(`M${k.h[0]} ${k.h[1] - 5} v-10`, { w: 5 }) + path(`M${k.h[0]} ${k.h[1] - 5} v-10`, { w: 2, stroke: PAPER }) : ''),
          top: arrow + G(AX, 20, k.ping === 2 ? -4 : 0, tagS, rect(-26, -13, 52, 26, { r: 8, fill: GOLD }) + text(0, 6, 'YOU', { size: 16 })) +
            (k.ping ? path(`M${AX - 32} 12 l-8 -4 M${AX - 34} 22 h-9 M${AX - 32} 32 l-8 4`, { w: 2.6 }) + (k.ping === 2 ? path(`M${AX - 30} 40 l-6 6`, { w: 2.6 }) : '') + sparkle(AX - 20, 44, 4) : '') + (k.mot ? motion(AX - 16, k.top + 30, 10, 'down') : ''),
        };
      }),
    });
  }

  // 17) WAITING-ON-AGENT — arms crossed, foot tapping, eyeing Grok's "..." bubble.
  {
    ZRO.define('waiting-on-agent', {
      label: 'Waiting on agent', cat: 'swarm', fps: 5, still: 4,
      frames: () => Array.from({ length: 12 }, (_, f) => {
        const tap = f % 2 === 1, sigh = f === 9 || f === 10;
        return {
          hx: 101, tilt: sigh ? 2 : 7, dy: sigh ? 2 : 0, brows: sigh ? 'sad' : 'angry', mouthShape: sigh ? 'o' : 'flat', mouth: 2, mouthW: sigh ? 3 : 4,
          L: [[78, 102], [84, 132], [116, 120]], R: [[120, 102], [112, 132], [84, 122]],
          F: [[84, 180], tap ? [118, 174] : [114, 180]],
          top: bd(2, 150, 104, 32) + bubble(132, 52, 58, 32, 166, 102) + [0, 1, 2].slice(0, Math.floor(f / 2) % 3 + 1).map((i) => `<circle cx="${147 + i * 14}" cy="68" r="3.6" fill="${INK}"/>`).join('') +
            (tap ? path('M134 182 l6 -2 M134 188 l7 1', { w: 2.2 }) : '') +
            (sigh ? G(80, 92, 0, 1, `<ellipse cx="0" cy="0" rx="${f === 9 ? 5 : 8}" ry="${f === 9 ? 3.5 : 5}" fill="${PAPER}" stroke="${INK}" stroke-width="2"/>`) : ''),
        };
      }),
    });
  }

  // 18) CATCH-PLANE — paper plane loops in, he snatches it, unfolds the message.
  {
    const plane = `<path d="M0 0 L-24 -9 L-15 0 L-24 9 Z" fill="${PAPER}" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/><path d="M0 0 L-15 0 L-20 5" fill="none" stroke="${INK}" stroke-width="2"/>`;
    const K = [
      { p: [30, 44, 8], tilt: -8, h: [132, 144] },
      { p: [58, 30, -12], tilt: -6, h: [132, 144], mouth: 3 },
      { p: [88, 24, 0], tilt: -2, h: [134, 140], mouth: 4 },
      { p: [118, 30, 16], tilt: 4, h: [146, 100], mouth: 5 },
      { p: [144, 44, 30], tilt: 8, h: [154, 72], mouth: 6 },
      { p: [162, 58, 40], tilt: 8, h: [158, 62], catch: true, mouth: 6, sy: .97 },
      { p: [162, 58, 30], tilt: 6, h: [158, 62], grin: true, spark: true },
      { p: null, tilt: 2, h: [140, 104], sheet: true, grin: true },
      { p: null, tilt: 4, h: [140, 104], sheet: true, smile: true, glint: true },
      { p: null, tilt: 4, h: [140, 104], sheet: true, smile: true, glint: true },
      { p: null, tilt: 0, h: [134, 134], smile: true },
      { p: null, tilt: -6, h: [132, 144] },
    ];
    ZRO.define('catch-plane', {
      label: 'Catch!', cat: 'swarm', fps: 10, still: 5,
      frames: () => K.map((k) => ({
        tilt: k.tilt, sy: k.sy, glint: k.glint, mouthShape: k.grin ? 'grin' : k.smile ? 'smile' : 'o', mouth: k.mouth || 3,
        R: ra(k.h[0], k.h[1]), L: [[78, 102], [64, 124], [68, 146]],
        over: k.sheet ? G(k.h[0] + 6, k.h[1] - 14, 6, 1, rect(-15, -18, 30, 34, { r: 2, w: 2.8 }) + agent(-11, -14, 'N', '#62d6ff', 11) + path('M-10 4 h20 M-10 10 h14', { w: 2 }) + chk(8, -9, 4, GREEN, 2.6)) : '',
        top: (k.p ? G(k.p[0], k.p[1], k.p[2], 1, plane) + (!k.catch && !k.spark ? G(k.p[0] - 30, k.p[1], k.p[2], 1, motion(0, 0, 10, 'left')) : '') : '') +
          (k.catch ? burst(160, 60, 14, 22, 8, 12) : '') + (k.spark ? sparkle(178, 44, 5) + sparkle(140, 40, 4) : ''),
      })),
    });
  }

  // 19) CONSENSUS — each agent raises a green card in turn; Zro nods, thumbs up.
  {
    const BX = [8, 46, 130, 168], BY = 42;
    const K = [{ up: 0, ponder: true }, { up: 1, ponder: true, pop: 0 }, { up: 2, ponder: true, pop: 1 }, { up: 3, ponder: true, pop: 2 }, { up: 4, pop: 3, nod: 1 },
      { up: 4, nod: 2 }, { up: 4, nod: 1 }, { up: 4, nod: 2 }, { up: 4, ok: true }, { up: 4, ok: true, glint: true }];
    ZRO.define('consensus', {
      label: 'Consensus', cat: 'swarm', fps: 6, still: 8,
      frames: () => K.map((k) => {
        const badges = BX.map((x, j) => {
          if (j >= k.up) return bd(j, x, BY, 24);
          const lift = j === k.pop ? 4 : 0, cy = BY - 16 - lift;
          return path(`M${x + 12} ${BY + 2} V${cy + 6}`, { w: 3 }) + rect(x - 1, cy - 12, 26, 18, { r: 3, fill: GREEN, w: 2.8 }) + chk(x + 11, cy - 3, 4, '#fff', 2.8) + bd(j, x, BY, 24) +
            (j === k.pop ? path(`M${x - 4} ${cy - 8} l-4 -3 M${x - 4} ${cy} h-5 M${x + 28} ${cy - 8} l4 -3 M${x + 28} ${cy} h5`, { w: 2.2 }) : '');
        }).join('');
        const th = [152, 92];
        return {
          hy: k.nod === 2 ? 81 : 76, tilt: k.ponder ? -6 : k.nod === 2 ? 2 : -2, glint: k.glint,
          mouthShape: k.ponder ? 'flat' : k.ok ? 'grin' : 'smile', mouth: 3, mouthW: k.ponder ? 3 : 5,
          R: k.ponder ? [[120, 102], [138, 128], [107, 95]] : k.ok ? ra(th[0], th[1]) : [[120, 102], [132, 124], [132, 146]],
          L: [[78, 102], [66, 124], [66, 146]],
          over: k.ok ? thumb(th) + sparkle(170, 76, 5) + sparkle(162, 112, 3) : '',
          top: badges + (k.nod === 2 ? path('M74 74 q-5 4 0 8 M124 74 q5 4 0 8', { w: 2 }) : ''),
        };
      }),
    });
  }

  // 20) VETO — wind back, arms slam into an X, giant red X stamps the proposal.
  {
    const X = (x, y, s) => G(x, y, 0, s, fatPath('M-22 -22 L22 22 M22 -22 L-22 22', RED, 9));
    const prop = (x, y, r, op) => G(x, y, r, 1, card('#57e3a0', 34, 44), op);
    const K = [
      { arms: 'rest', p: [160, 96, 0] },
      { arms: 'back', p: [160, 96, 0], lean: -4, brows: 'angry', mouth: 'flat' },
      { arms: 'x', p: [160, 96, 4], lean: 3, x: 1.35, mot: true, mouth: 'o' },
      { arms: 'x', p: [160, 96, 6], lean: 2, x: 1, shake: 2, mouth: 'frown' },
      { arms: 'x', p: [162, 98, 8], lean: 2, x: 1.05, shake: -2, mouth: 'frown' },
      { arms: 'x', p: [162, 98, 8], x: 1, mouth: 'frown' },
      { arms: 'x', p: [168, 130, 30, .6], x: 0, mouth: 'frown', mot2: true },
      { arms: 'x', p: null, mouth: 'flat' },
      { arms: 'mid', p: null, mouth: 'flat' },
      { arms: 'rest', p: null, mouth: 'flat', glint: true },
    ];
    const A = {
      rest: [[[78, 102], [66, 124], [66, 146]], [[120, 102], [132, 124], [132, 146]]],
      back: [[[78, 102], [56, 120], [50, 138]], [[120, 102], [142, 120], [148, 138]]],
      x: [[[78, 102], [92, 132], [128, 86]], [[120, 102], [106, 132], [70, 86]]],
      mid: [[[78, 102], [76, 130], [100, 130]], [[120, 102], [122, 130], [98, 132]]],
    };
    ZRO.define('veto', {
      label: 'Veto', cat: 'swarm', fps: 10, still: 3,
      frames: () => K.map((k) => ({
        rot: k.lean || 0, dx: k.shake || 0, brows: k.brows || (k.arms === 'x' ? 'angry' : undefined), mouthShape: k.mouth || 'o', mouth: 4, glint: k.glint,
        L: A[k.arms][0], R: A[k.arms][1],
        top: (k.p ? prop(k.p[0], k.p[1], k.p[2], k.p[3]) : '') + (k.x ? X(160, 96, k.x) : '') +
          (k.mot ? motion(66, 70, 10, 'up') + motion(132, 70, 10, 'up') + burst(160, 96, 34, 42, 10) : '') +
          (k.shake ? path('M132 64 l-6 -6 M188 64 l6 -6 M132 128 l-6 6 M188 128 l6 6', { w: 2.4 }) : '') + (k.mot2 ? motion(168, 108, 10, 'up') : ''),
      })),
    });
  }

  // 21) RETRY — circular arrow spins, nervous wait, turns green, wipes his brow.
  {
    const spin = (x, y, rot, c, ok) => G(x, y, rot, 1, arc(0, 0, 17, 20, 320, { w: 9 }) + arc(0, 0, 17, 20, 320, { w: 4.5, stroke: c }) +
      `<path d="M${n(17 * Math.cos(rad(20)) - 8)} ${n(17 * Math.sin(rad(20)) - 6)} L${n(17 * Math.cos(rad(20)) + 8)} ${n(17 * Math.sin(rad(20)) - 6)} L${n(17 * Math.cos(rad(20)))} ${n(17 * Math.sin(rad(20)) + 6)} Z" fill="${c}" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>`) +
      (ok ? bigChk(x + 1, y + 2, 7) : '');
    const K = [
      { r: 0 }, { r: 45 }, { r: 90, sw: 1 }, { r: 135, sw: 1 }, { r: 180, sw: 2 }, { r: 225, sw: 2, wavy: true },
      { r: 270, ok: true, sw: 2, mouth: 'o' },
      { r: 270, ok: true, wipe: 0, sw: 2 }, { r: 270, ok: true, wipe: 1, fly: 1 }, { r: 270, ok: true, fly: 2, phew: true }, { r: 270, ok: true, phew: true, glint: true },
      { r: 315 },
    ];
    ZRO.define('retry', {
      label: 'Retrying', cat: 'swarm', fps: 8, still: 8,
      frames: () => K.map((k) => {
        const lh = k.wipe === 0 ? [82, 64] : k.wipe === 1 ? [112, 60] : [66, 146];
        return {
          tilt: k.ok ? -2 : 6, dy: k.phew ? 2 : 0, glint: k.glint, brows: k.ok ? undefined : 'sad',
          mouthShape: k.mouth || (k.phew ? 'smile' : k.wavy || k.sw ? 'wavy' : 'flat'), mouth: 3, mouthW: k.phew ? 5 : 4,
          L: k.wipe != null ? la(lh[0], lh[1], k.wipe ? 74 : 56, 70) : la(lh[0], lh[1] - (k.phew ? 2 : 0), 66, 124),
          R: k.ok ? [[120, 102], [134, 124], [132, 146]] : [[120, 102], [138, 124], [118, 128]],
          head: k.sw && !k.fly && k.wipe == null ? sweat(118, 60, k.sw === 2 ? 1 : .8) : '',
          top: spin(156, 46, k.r, k.ok ? GREEN : SKY, k.ok) + (k.ok && k.wipe == null && !k.phew ? burst(156, 46, 26, 32, 8) : '') +
            (k.fly ? sweat(120 + k.fly * 14, 56 - k.fly * 8, .9) + motion(116 + k.fly * 14, 60 - k.fly * 8, 6, 'left') : '') +
            (k.phew ? text(56, 52, 'phew', { size: 14, rot: -10 }) : ''),
        };
      }),
    });
  }

  // 22) RATE-LIMITED — STOP sign up, palm out; incoming requests bonk off and bounce away.
  {
    const oct = (x, y, r, rot) => { const pts = []; for (let i = 0; i < 8; i++) { const a = rad(22.5 + i * 45); pts.push(`${n(Math.cos(a) * r)},${n(Math.sin(a) * r)}`); }
      return G(x, y, rot, 1, `<polygon points="${pts.join(' ')}" fill="${RED}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` + text(0, 5, 'STOP', { size: 13, fill: '#fff' })); };
    const req = (x, y, rot, op) => G(x, y, rot, 1, rect(-11, -8, 22, 16, { r: 2, w: 2.6 }) + path('M-10 -7 L0 1 L10 -7', { w: 2 }), op);
    const K = [
      { h: [140, 100], q: [190, 82, 0], sr: 0 },
      { h: [156, 86], q: [176, 82, 0], sr: 3, push: true },
      { h: [154, 86], q: [168, 84, 0], hit: true, sr: 3, sy: .98 },
      { h: [152, 88], q: [180, 70, 30], sr: -2 },
      { h: [152, 88], q: [190, 60, 60, .4], sr: 0 },
      { h: [148, 92], q: null, sr: 0, tick: 1 },
      { h: [148, 92], q: [190, 96, 0], sr: 0 },
      { h: [156, 86], q: [168, 88, 0], hit: true, sr: 3, sy: .98 },
      { h: [152, 88], q: [182, 104, -30], sr: -2 },
      { h: [146, 94], q: null, sr: 0, tick: 2 },
    ];
    ZRO.define('rate-limited', {
      label: 'Rate limited', cat: 'swarm', fps: 8, still: 2,
      frames: () => K.map((k, f) => {
        const ca = rad(-90 + f * 36);
        return {
          rot: k.push ? 2 : 0, sy: k.sy, brows: 'angry', mouthShape: k.hit ? 'o' : 'flat', mouth: 3, tilt: 4,
          L: la(60, 128, 52, 128), R: ra(k.h[0], k.h[1], 146, 106),
          over: path('M58 130 L46 70', { w: 4 }) + oct(44, 52, 24, k.sr) + path(`M${k.h[0] - 3} ${k.h[1] - 6} v-8 M${k.h[0] + 2} ${k.h[1] - 6} v-9`, { w: 2.4 }),
          top: (k.q ? req(k.q[0], k.q[1], k.q[2], k.q[3]) : '') + (k.hit ? star(162, 76, 8) + burst(162, 84, 12, 18, 6, 20) : '') +
            circle(170, 22, 13, { w: 2.8 }) + path(`M170 22 L${n(170 + Math.cos(ca) * 9)} ${n(22 + Math.sin(ca) * 9)} M170 22 v-6`, { w: 2.4 }) + text(170, 48, '429', { size: 12, mono: true }),
        };
      }),
    });
  }

  // 23) OFFLINE — greyed out and slumped, cable unplugged and sparking, signal slashed.
  {
    const GREY = '#8d939b';
    const wifi = (x, y, on) => `<g opacity="${on ? 1 : .45}">${arc(x, y + 8, 7, 225, 315, { w: 3.4, stroke: INK })}${arc(x, y + 8, 15, 225, 315, { w: 3.4, stroke: INK })}${arc(x, y + 8, 23, 225, 315, { w: 3.4, stroke: INK })}<circle cx="${x}" cy="${y + 8}" r="3" fill="${INK}"/></g>` +
      fatPath(`M${x - 17} ${y - 18} L${x + 17} ${y + 12}`, RED, 3.5);
    const K = [
      { sp: 2, tilt: -10, dy: 4 }, { sp: 1, tilt: -11, dy: 4 }, { sp: 0, tilt: -13, dy: 5 }, { sp: 0, tilt: -14, dy: 6 },
      { sp: 2, tilt: -10, dy: 4 }, { sp: 1, tilt: -4, dy: 3, look: true }, { sp: 0, tilt: -4, dy: 3, look: true },
      { sp: 2, tilt: -8, dy: 4 }, { sp: 0, tilt: -12, dy: 5 }, { sp: 0, tilt: -14, dy: 6, sigh: true }, { sp: 1, tilt: -14, dy: 6, sigh: true }, { sp: 0, tilt: -12, dy: 5 },
    ];
    ZRO.define('offline', {
      label: 'Offline', cat: 'swarm', fps: 5, still: 0,
      frames: () => K.map((k, f) => {
        const d = k.dy;
        return {
          dy: d, hy: 80, tilt: k.tilt, brows: 'sad', mouthShape: 'frown', mouth: 3, shades: 'on', 
          L: [[78, 102], [70, 128], [68, 154]], R: [[120, 102], [128, 128], [130, 154]],
          // grey wash over torso and head = "powered down"
          mid: `<path d="M74 ${98 + d} Q99 ${92 + d} 124 ${98 + d} L121 ${145 + d} Q99 ${148 + d} 77 ${145 + d} Z" fill="${GREY}" opacity=".35"/>`,
          head: `<circle cx="99" cy="${80 + d}" r="15" fill="${GREY}" opacity=".3"/>`,
          over: path(`M80 ${140 + d} Q58 ${146 + d} 60 166 Q62 182 52 182`, { w: 4.5 }),
          top: rect(6, 136, 22, 32, { r: 4, w: 3 }) + path('M14 146 v7 M21 146 v7', { w: 3 }) + `<circle cx="17.5" cy="160" r="2" fill="${INK}"/>` +
            G(48, 180, -8 + (f % 3) * 2, 1, rect(-8, -8, 14, 14, { r: 3, fill: GREY, w: 2.8 }) + path('M-8 -4 h-7 M-8 3 h-7', { w: 3 })) +
            (k.sp === 2 ? star(34, 164, 8) + burst(34, 164, 9, 15, 6, f * 15, INK, 2.4) : k.sp === 1 ? burst(34, 166, 4, 10, 5, 30, INK, 2.4) + star(34, 166, 4) : '') +
            wifi(162, 40, f % 4 < 2) + (k.sigh ? text(66, 66, '...', { size: 18 }) : ''),
        };
      }),
    });
  }

  // 24) ERROR — red ! slams in, Zro jolts up, shades fly up, sweating and shaking.
  {
    const warn = (s, flash) => G(158, 38, 0, s, `<path d="M0 -26 L26 20 L-26 20 Z" fill="${flash ? '#fff' : RED}" stroke="${INK}" stroke-width="3.4" stroke-linejoin="round"/>` +
      text(0, 15, '!', { size: 30, fill: flash ? RED : '#fff' }));
    const K = [
      { w: 0 },
      { w: .5, tilt: 6, mouth: 3 },
      { w: 1.25, shock: true, lift: 14, sy: 1.06, arms: 'up', burst: true },
      { w: 1, shock: true, lift: 6, arms: 'up', sw: 1 },
      { w: 1, shock: true, sy: .93, dy: 3, arms: 'cheek', sw: 1 },
      { w: 1, shock: true, dx: -3, arms: 'cheek', sw: 2 },
      { w: 1, shock: true, dx: 3, arms: 'cheek', sw: 2, flash: true },
      { w: 1, shock: true, dx: -2, arms: 'cheek', sw: 2 },
      { w: 1, shock: true, dx: 2, arms: 'cheek', sw: 2, flash: true },
      { w: 1, shock: true, arms: 'cheek', sw: 2 },
    ];
    const A = {
      up: [[[78, 102], [54, 92], [48, 66]], [[120, 102], [144, 92], [128, 66]]],
      cheek: [[[78, 102], [62, 112], [78, 84]], [[120, 102], [136, 112], [120, 84]]],
    };
    ZRO.define('error', {
      label: 'Error!', cat: 'swarm', fps: 10, still: 4,
      frames: () => K.map((k) => ({
        lift: k.lift || 0, sy: k.sy, dy: k.dy || 0, dx: k.dx || 0, tilt: k.tilt || 0,
        shades: k.shock ? 'up' : 'on', eyes: 'wide', brows: k.shock ? 'up' : undefined, mouthShape: 'o', mouth: k.shock ? 7 : k.mouth || 2.5, mouthW: k.shock ? 5 : 4,
        L: k.arms ? A[k.arms][0] : undefined, R: k.arms ? A[k.arms][1] : undefined,
        head: k.sw ? sweat(118, 64, 1) + (k.sw === 2 ? sweat(78, 66, .8) : '') : '',
        top: (k.w ? warn(k.w, k.flash) : '') + (k.burst ? burst(158, 42, 34, 44, 10) + motion(99, 192, 6, 'down') : '') +
          (k.dx ? path(`M${k.dx > 0 ? 62 : 136} 70 v14 M${k.dx > 0 ? 56 : 142} 74 v8`, { w: 2.4 }) : ''),
      })),
    });
  }

  // 25) RECOVERED — bandaged head, woozy stars clear, pops up with a thumbs up.
  {
    const band = (hx, hy) => G(hx + 9, hy - 12, 35, 1, rect(-11, -4, 22, 8, { r: 3, fill: '#f5d6a8', w: 2.2 })) + G(hx + 9, hy - 12, -55, 1, rect(-11, -4, 22, 8, { r: 3, fill: '#f5d6a8', w: 2.2 })) +
      `<circle cx="${hx + 9}" cy="${hy - 12}" r="1.4" fill="${INK}"/>`;
    const stars = (f) => [0, 1, 2].map((i) => { const a = rad(f * 50 + i * 120); return star(99 + Math.cos(a) * 26, 50 + Math.sin(a) * 7, 5); }).join('');
    const K = [
      { woozy: true, tilt: -8 }, { woozy: true, tilt: 6 }, { woozy: true, tilt: -4 },
      { tilt: 0, sy: .94, dy: 3, mouth: 'flat', blink: true },
      { tilt: -4, lift: 8, sy: 1.05, th: [150, 72], mouth: 'grin' },
      { tilt: -3, th: [148, 82], mouth: 'grin', spark: 1, glint: true },
      { tilt: -3, th: [148, 84], mouth: 'grin', spark: 2 },
      { tilt: -3, th: [148, 82], mouth: 'grin', spark: 1, glint: true },
      { tilt: -2, th: [148, 84], dy: 1, mouth: 'smile', spark: 2 },
      { tilt: -2, th: [148, 84], mouth: 'smile' },
      { tilt: 0, mouth: 'smile', th: [140, 112] },
      { tilt: 2, mouth: 'flat' },
    ];
    ZRO.define('recovered', {
      label: 'Recovered', cat: 'swarm', fps: 8, still: 5,
      frames: () => K.map((k, f) => {
        const d = k.dy || 0;
        return {
          tilt: k.tilt, dy: d, lift: k.lift || 0, sy: k.sy, glint: k.glint,
          shades: 'on', brows: k.woozy ? 'sad' : undefined, mouthShape: k.woozy ? 'wavy' : k.mouth, mouth: 4,
          R: k.th ? ra(k.th[0], k.th[1] - d, 150, 112) : undefined,
          head: band(99, 76 + d),
          over: (k.th ? thumb(k.th) : '') + (k.spark === 1 ? sparkle(168, 66, 5) + sparkle(160, 50, 3) + heart(174, 88, .7, GREEN) : k.spark === 2 ? sparkle(170, 62, 4) + sparkle(164, 46, 4) + heart(174, 86, .75, GREEN) : ''),
          top: k.woozy ? stars(f) : '',
        };
      }),
    });
  }
})();
