// PACK D — swag, idle & life moods. Frame-by-frame keys, no tweening.
// Stage 200x200 · Zro at x≈99, feet y≈184, head (99,76) r17, shoulders (78,102)/(120,102).
(() => {
  const { INK, PAPER, GOLD, RED, GREEN, PINK, SKY, n, tube, hand, path, circle, rect, text, sparkle, star, heart, motion, zzz, sweat } = ZRO.h;

  // ---------- local helpers ----------
  const LS = [78, 102], RS = [120, 102];
  const La = (ex, ey, x, y) => [LS, [ex, ey], [x, y]];
  const Ra = (ex, ey, x, y) => [RS, [ex, ey], [x, y]];
  const G = (t, s) => `<g transform="${t}">${s}</g>`;
  const ORANGE = '#ff8a3d', PURPLE = '#8b5cf6', WOOD = '#c98a4b', GREY = '#d9d9d9';
  // little tube "finger" sticking out of a hand
  const finger = (x1, y1, x2, y2) => path(`M${n(x1)} ${n(y1)} L${n(x2)} ${n(y2)}`, { w: 6.5 }) + path(`M${n(x1)} ${n(y1)} L${n(x2)} ${n(y2)}`, { w: 2.4, stroke: PAPER });
  const note = (x, y, s = 1, o = 1) => G(`translate(${n(x)} ${n(y)}) scale(${n(s)})`,
    `<g opacity="${n(o)}"><ellipse cx="0" cy="0" rx="4.8" ry="3.5" transform="rotate(-22)" fill="${INK}"/>${path('M4 -1 V-15 q6 3 6 9', { w: 2.6 })}</g>`);
  const dnote = (x, y, s = 1, o = 1) => G(`translate(${n(x)} ${n(y)}) scale(${n(s)})`,
    `<g opacity="${n(o)}"><ellipse cx="0" cy="0" rx="4.5" ry="3.3" transform="rotate(-22)" fill="${INK}"/><ellipse cx="13" cy="-3" rx="4.5" ry="3.3" transform="rotate(-22 13 -3)" fill="${INK}"/>${path('M4 -1 V-16 L17 -19 V-4', { w: 2.6 })}${path('M4 -12 L17 -15', { w: 3 })}</g>`);
  // scrolling ground dashes (off grows → dashes slide left)
  const ground = (off, y = 193) => { let s = ''; for (let x = 10 - (((off % 40) + 40) % 40); x < 190; x += 40) { const a = Math.max(10, x), b = Math.min(190, x + 18); if (b > a + 1) s += path(`M${n(a)} ${y} H${n(b)}`, { w: 3 }); } return s; };
  const steam = (x, y, f, o = 1) => [0, 1].map((i) => path(`M${n(x + i * 8)} ${n(y)} q${f % 2 ? 4 : -4} -5 0 -10 q${f % 2 ? -4 : 4} -5 0 -10`, { w: 2.4, op: o * (i === f % 2 ? 1 : .55) })).join('');
  const shadow = (x, y, rx, o = .14) => `<ellipse cx="${n(x)}" cy="${n(y)}" rx="${n(rx)}" ry="3.5" fill="${INK}" opacity="${n(o)}"/>`;
  const headphones = (hx, hy, cupR = true) => path(`M${n(hx - 18)} ${n(hy)} Q${n(hx - 19)} ${n(hy - 25)} ${n(hx)} ${n(hy - 25)} Q${n(hx + 19)} ${n(hy - 25)} ${n(hx + 18)} ${n(hy)}`, { w: 4.5 }) +
    rect(hx - 24, hy - 8, 9, 16, { fill: RED, r: 4, w: 3 }) + (cupR ? rect(hx + 15, hy - 8, 9, 16, { fill: RED, r: 4, w: 3 }) : '');
  const bill = (x, y, r, o = 1, s = 1) => G(`translate(${n(x)} ${n(y)}) rotate(${n(r)}) scale(${n(s)})`, `<g opacity="${n(o)}">${rect(-10, -5.5, 20, 11, { fill: GREEN, w: 2.2, r: 1.5 })}<circle cx="0" cy="0" r="3.4" fill="#bff0cf" stroke="${INK}" stroke-width="1.4"/></g>`);
  const puff = (x, y, s, o = 1) => G(`translate(${n(x)} ${n(y)}) scale(${n(s)})`,
    `<path d="M-22 6 q-10 -2 -6 -12 q-4 -12 10 -12 q4 -10 16 -6 q10 -8 18 2 q12 0 10 12 q8 8 -2 14 q-2 10 -14 8 q-8 6 -16 0 q-12 4 -16 -6z" fill="${PAPER}" stroke="${INK}" stroke-width="${n(3 / s)}" stroke-linejoin="round" opacity="${n(o)}"/>`);
  const burst = (x, y, r1, r2, k = 8, w = 2.6) => { let d = ''; for (let i = 0; i < k; i++) { const a = Math.PI * 2 / k * i + .3; d += `M${n(x + Math.cos(a) * r1)} ${n(y + Math.sin(a) * r1)} L${n(x + Math.cos(a) * r2)} ${n(y + Math.sin(a) * r2)} `; } return path(d, { w }); };

  // ---------- 1) Moonwalk ----------
  // Facing right; the flat foot glides back (left) while the other sits on its toe, then they trade.
  ZRO.define('moonwalk', {
    label: 'Moonwalk', cat: 'swag', fps: 8, still: 1,
    frames: () => {
      // [Lx, Lflat?, Rx, Rflat?]
      const K = [[100, 1, 106, 0], [90, 1, 113, 0], [80, 1, 120, 0], [72, 1, 127, 0], [76, 0, 128, 1], [83, 0, 118, 1], [90, 0, 108, 1], [97, 0, 100, 1]];
      return K.map(([lx, lf, rx, rf], i) => {
        const dy = i % 4 === 0 ? 1 : 0;
        const fL = [lx, lf ? 180 : 171], fR = [rx, rf ? 180 : 171];
        const knee = (hip, f, flat) => flat ? [(hip + f[0]) / 2, 162 + dy / 2] : [(hip + f[0]) / 2 + 22, 154 + dy / 2];
        const slide = lf ? fL : fR, pump = i % 4 < 2;
        return {
          dy, rot: 4, hx: 102, tilt: 5, mouth: 3, mouthW: 3.5, mouthX: 7,
          F: [fL, fR], K: [knee(86, fL, lf), knee(112, fR, rf)],
          L: pump ? La(60, 118, 84, 112) : La(62, 122, 72, 132),
          R: pump ? Ra(140, 120, 142, 140) : Ra(136, 122, 148, 132),
          over: motion(slide[0] + 18, 184, 9, 'right'),
          top: (i === 2 || i === 3 ? text(150, 46, 'hee-hee!', { size: 15, rot: -8 }) : '') + (i === 3 ? sparkle(166, 26, 4) : '') + (i === 7 ? sparkle(40, 60, 4) : ''),
        };
      });
    },
  });

  // ---------- 2) Breakdance ----------
  ZRO.define('breakdance', {
    label: 'Breakdance', cat: 'swag', fps: 9, still: 6,
    frames: () => {
      const spin = (rot, F, i) => ({
        rot, lift: 108, sy: .88, noShadow: true, tilt: 0, mouthShape: 'grin', mouth: 3,
        F, K: [[(86 + F[0][0]) / 2 - 8, (144 + F[0][1]) / 2], [(112 + F[1][0]) / 2 + 8, (144 + F[1][1]) / 2]],
        L: La(56, 86, 72, 60), R: Ra(142, 86, 126, 60),
        top: shadow(99, 190, 30) + path(i % 2 ? 'M40 96 Q99 60 160 96' : 'M44 104 Q99 132 156 104', { w: 2.6, dash: '6 6' }) +
          motion(i % 2 ? 36 : 164, 120, 12, i % 2 ? 'left' : 'right') + (i % 3 === 0 ? sparkle(170, 40, 5) : sparkle(30, 44, 4)),
      });
      return [
        { tilt: -6, dy: 1, F: [[74, 180], [124, 177]], L: La(56, 96, 70, 76), R: Ra(142, 118, 130, 138), mouthShape: 'smile', top: motion(42, 160, 8, 'left') },
        { tilt: 6, dy: 1, F: [[74, 177], [124, 180]], L: La(56, 118, 68, 138), R: Ra(142, 96, 128, 76), mouthShape: 'smile', top: motion(156, 160, 8, 'right') },
        { dy: 12, sy: .92, F: [[70, 180], [128, 180]], K: [[60, 160], [138, 160]], L: La(62, 126, 70, 150), R: Ra(136, 126, 128, 150), tilt: 0, mouth: 2 },
        { rot: 82, sy: .78, lift: 36, dx: -46, noShadow: true, F: [[70, 156], [118, 168]], K: [[60, 140], [128, 150]], L: La(60, 80, 54, 60), R: Ra(140, 120, 142, 134), mouthShape: 'grin', top: shadow(80, 190, 40) + motion(150, 60, 10, 'up') },
        spin(180, [[54, 172], [144, 172]], 0),
        spin(186, [[66, 158], [134, 190]], 1),
        spin(180, [[44, 160], [154, 160]], 2),
        spin(174, [[66, 190], [134, 158]], 3),
        spin(180, [[54, 172], [144, 172]], 4),
        spin(186, [[90, 186], [108, 186]], 5),
        { rot: 82, sy: .78, lift: 36, dx: -46, noShadow: true, F: [[66, 150], [124, 160]], K: [[56, 130], [136, 146]], L: La(60, 80, 54, 60), R: Ra(140, 120, 142, 134), mouthShape: 'grin', top: shadow(80, 190, 40) },
        { tilt: 8, dy: 0, F: [[78, 180], [120, 180]], L: La(102, 124, 116, 116), R: Ra(98, 128, 84, 120), mouthShape: 'smile', mouthX: 7, glint: true, top: sparkle(122, 64, 5) + sparkle(134, 54, 3) },
        { tilt: 8, dy: 1, F: [[78, 180], [120, 180]], L: La(102, 125, 116, 117), R: Ra(98, 129, 84, 121), mouthShape: 'smile', mouthX: 7, top: sparkle(124, 62, 3) },
      ];
    },
  });

  // ---------- 3) Dab ----------
  ZRO.define('dab', {
    label: 'Dab', cat: 'swag', fps: 8, still: 3,
    frames: () => {
      const neutral = { mouthShape: 'smile', mouth: 2 };
      const antic = { dy: 4, sy: .96, L: La(66, 122, 90, 120), R: Ra(132, 122, 108, 120), mouth: 2, brows: 'angry' };
      // the bent arm must cross IN FRONT of the face, so it is drawn in `over` (the real arm is tucked away)
      const tuck = (sh) => [sh, sh, [sh[0] + (sh[0] < 99 ? 4 : -4), sh[1] + 2]];
      const bent = (sh, el, hd, k) => tube(`M${sh[0]} ${sh[1] + k} Q${el[0]} ${el[1] + k} ${hd[0]} ${hd[1] + k}`, 9) + hand([hd[0], hd[1] + k]);
      const dabR = (k) => ({
        dy: k === 0 ? -2 : 0, hx: 92, hy: 86, tilt: -20, mouth: 2, mouthW: 3,
        R: Ra(148, 80, 174 + (k === 0 ? 4 : 0), 52 - (k === 0 ? 4 : 0)), L: tuck(LS),
        over: bent(LS, [58, 84], [128, 62], k === 0 ? -2 : 0),
        top: (k === 0 ? motion(178, 80, 12, 'down') : '') + text(156, 108, 'DAB!', { size: k === 0 ? 22 : 19, rot: -10 }) + (k === 1 ? sparkle(186, 34, 5) : sparkle(150, 30, 4)),
      });
      const dabL = (k) => ({
        dy: k === 0 ? -2 : 0, hx: 106, hy: 86, tilt: 20, mouth: 2, mouthW: 3, mouthX: 3,
        L: La(50, 80, 24 - (k === 0 ? 4 : 0), 52 - (k === 0 ? 4 : 0)), R: tuck(RS),
        over: bent(RS, [140, 84], [70, 62], k === 0 ? -2 : 0),
        top: (k === 0 ? motion(20, 80, 12, 'down') : '') + text(44, 110, 'DAB!', { size: k === 0 ? 22 : 19, rot: 10 }) + (k === 1 ? sparkle(14, 34, 5) : sparkle(50, 30, 4)),
      });
      return [neutral, antic, dabR(0), dabR(1), dabR(2), antic, dabL(0), dabL(1), dabL(2), { ...neutral, glint: true, top: sparkle(122, 66, 4) }];
    },
  });

  // ---------- 4) DJ scratch ----------
  ZRO.define('dj-scratch', {
    label: 'DJ scratch', cat: 'swag', fps: 10, still: 2,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const sx = [124, 140, 128, 144, 124, 140, 130, 146][f];
      const ear = f < 5, dy = f % 2 ? 2 : 0;
      const ang = (sx - 124) * 6, rad = ang * Math.PI / 180;
      const deck = (cx, a) => `<ellipse cx="${cx}" cy="133" rx="27" ry="8" fill="${GREY}" stroke="${INK}" stroke-width="3"/><ellipse cx="${cx}" cy="132" rx="21" ry="6" fill="${INK}"/><ellipse cx="${cx}" cy="132" rx="6" ry="2" fill="${GOLD}"/>` +
        path(`M${cx} 132 L${n(cx + Math.cos(a) * 18)} ${n(132 + Math.sin(a) * 5)}`, { w: 2, stroke: '#fff' });
      return {
        dy, tilt: f % 2 ? 6 : -4, mouthShape: f % 4 < 2 ? 'smile' : 'o', mouth: f % 4 < 2 ? 2 : 3,
        L: ear ? La(56, 100, 76, 76 - dy) : La(56, 86, 64, f === 5 ? 46 : 56),
        R: Ra(146, 118, sx, 128 - dy),
        head: headphones(99, 76 + dy, true),
        mid: rect(26, 134, 148, 52, { fill: INK, r: 4, w: 3 }) + rect(32, 140, 136, 40, { fill: '#2a2a2a', r: 3, w: 0 }) + text(100, 168, 'ZRO', { size: 16, fill: GOLD }) +
          `<circle cx="44" cy="152" r="3" fill="${f % 2 ? SKY : PINK}"/><circle cx="156" cy="152" r="3" fill="${f % 2 ? PINK : SKY}"/>` +
          deck(64, 0.6 + f * 1.3) + deck(136, rad) + rect(93, 129, 12, 5, { fill: GREY, w: 2, r: 1.5 }),
        top: motion(sx + (f % 2 ? 16 : -16), 118, 7, f % 2 ? 'right' : 'left') +
          note(30 + (f % 4) * 3, 70 - (f % 4) * 9, 1, 1 - (f % 4) * .2) + dnote(160, 66 - ((f + 2) % 4) * 9, .9, 1 - ((f + 2) % 4) * .2) +
          (f % 4 === 1 ? text(170, 108, 'wikka', { size: 12, rot: -12 }) : f % 4 === 3 ? text(170, 108, 'wub!', { size: 13, rot: 10 }) : ''),
      };
    }),
  });

  // ---------- 5) Skateboard ----------
  ZRO.define('skateboard', {
    label: 'Skateboard', cat: 'swag', fps: 8, still: 5,
    frames: () => {
      const board = (w) => path('M54 184 Q56 190 64 190 H136 Q144 190 146 184', { w: 9 }) + path('M54 184 Q56 190 64 190 H136 Q144 190 146 184', { w: 3.5, stroke: PINK }) +
        [70, 130].map((x) => circle(x, 198, 4.8, { fill: GOLD, w: 2.6 }) + path(`M${x - 3 * Math.cos(w)} ${n(198 - 3 * Math.sin(w))} L${n(x + 3 * Math.cos(w))} ${n(198 + 3 * Math.sin(w))}`, { w: 1.8 })).join('');
      // lift 8 everywhere: body y 192 = ground (stage 184 → shoe bottoms 193)
      const P = [
        { F: [[88, 182], [118, 182]], dy: 2, L: La(62, 116, 56, 130), R: Ra(140, 116, 150, 126) },
        { F: [[76, 199], [118, 182]], dy: 8, K: [[74, 172], [124, 166]], L: La(60, 120, 62, 140), R: Ra(140, 110, 152, 116) },
        { F: [[58, 197], [118, 182]], dy: 8, K: [[64, 176], [124, 166]], L: La(58, 120, 72, 136), R: Ra(142, 110, 154, 112) },
        { F: [[60, 184], [118, 182]], dy: 4, K: [[62, 160], [122, 168]], L: La(62, 120, 66, 134), R: Ra(140, 114, 152, 118) },
        { F: [[84, 182], [120, 182]], dy: 2, L: La(58, 108, 46, 112), R: Ra(142, 108, 154, 112) },
        { F: [[82, 182], [120, 182]], dy: 4, rot: 3, L: La(56, 104, 42, 104), R: Ra(144, 104, 158, 100), glint: true },
        { F: [[80, 182], [122, 182]], dy: 12, K: [[66, 168], [132, 168]], L: La(62, 124, 66, 146), R: Ra(136, 124, 132, 146) },
        { F: [[84, 176], [118, 172]], dy: 4, lift: 40, rot: -10, K: [[66, 156], [136, 152]], L: La(56, 88, 46, 72), R: Ra(142, 88, 152, 70), mouthShape: 'grin', motion: 1 },
        { F: [[84, 174], [118, 174]], dy: 4, lift: 46, K: [[64, 154], [136, 154]], L: La(54, 92, 40, 80), R: Ra(144, 92, 158, 80), mouthShape: 'grin', star: 1 },
        { F: [[82, 182], [120, 182]], dy: 12, sy: .92, K: [[64, 168], [134, 168]], L: La(58, 116, 46, 124), R: Ra(140, 116, 152, 124), mouthShape: 'smile', land: 1 },
      ];
      return P.map((p, i) => ({
        ...p, lift: (p.lift || 0) + 8, tilt: 4, hx: 101, mouthX: 7, mouthShape: p.mouthShape || 'smile', mouth: 2,
        back: board(i * 1.1),
        top: ground(i * 14, 194) + motion(30, 120, 10, 'left') + (p.motion ? motion(99, 172, 10, 'down') : '') + (p.star ? star(160, 40, 7) + sparkle(36, 40, 4) : '') +
          (p.land ? motion(46, 186, 8, 'left') + motion(152, 186, 8, 'right') : ''),
      }));
    },
  });

  // ---------- 6) Walking ----------
  ZRO.define('walking', {
    label: 'Walking', cat: 'swag', fps: 8, still: 0,
    frames: () => {
      // one leg's path (x offset from its hip, y, knee push) over 8 frames: contact-front, down, passing(planted), up, contact-back, lift, passing(swing), reach
      const leg = [[13, 182, 0], [6, 182, 0], [0, 181, 0], [-6, 180, 0], [-11, 175, -2], [-6, 167, 8], [2, 162, 14], [10, 174, 8]];
      const bob = [0, 3, 0, -3, 0, 3, 0, -3];
      return bob.map((dy, i) => {
        const r = leg[i], l = leg[(i + 4) % 8];
        const fL = [82 + l[0], l[1]], fR = [116 + r[0], r[1]];
        const sw = [1, .6, 0, -.6, -1, -.6, 0, .6][i];  // + = right arm forward
        return {
          dy, hx: 102, mouthX: 8, tilt: 3, mouthShape: 'smile', mouth: 2,
          F: [fL, fR], K: [[(86 + fL[0]) / 2 + 4 + l[2], (144 + dy + fL[1]) / 2], [(112 + fR[0]) / 2 + 4 + r[2], (144 + dy + fR[1]) / 2]],
          L: La(70 - sw * 6, 124, 70 - sw * 14, 144 + Math.abs(sw) * -4),
          R: Ra(128 + sw * 6, 124, 128 + sw * 14, 144 + Math.abs(sw) * -4),
          top: ground(i * 6),
        };
      });
    },
  });

  // ---------- 7) Running ----------
  ZRO.define('running', {
    label: 'Running', cat: 'swag', fps: 12, still: 3,
    frames: () => {
      // contact, down, push-off, flight (per side)
      const leg = [[30, 180, 0], [10, 180, 0], [-14, 180, 0], [-30, 168, -10], [-24, 154, -6], [0, 152, 22], [20, 158, 26], [32, 172, 10]];
      const lifts = [0, 0, 4, 12, 0, 0, 4, 12], dys = [0, 5, 1, -2, 0, 5, 1, -2];
      return lifts.map((lift, i) => {
        const r = leg[i], l = leg[(i + 4) % 8], dy = dys[i];
        const fL = [86 + l[0], l[1]], fR = [112 + r[0], r[1]];
        const fwdR = i < 4;
        return {
          dy, lift, rot: 8, hx: 104, mouthX: 8, tilt: 6, mouthShape: 'grin', mouth: 2,
          F: [fL, fR], K: [[(86 + fL[0]) / 2 + 8 + l[2], (144 + dy + fL[1]) / 2], [(112 + fR[0]) / 2 + 8 + r[2], (144 + dy + fR[1]) / 2]],
          L: fwdR ? La(56, 126, 52, 106) : La(92, 132, 104, 112),
          R: fwdR ? Ra(124, 136, 112, 116) : Ra(150, 132, 156, 112),
          top: ground(i * 13) + motion(36, 104, 14, 'left') + motion(40, 150, 10, 'left') + (i % 4 === 3 ? sweat(146, 40, .9) : ''),
        };
      });
    },
  });

  // ---------- 8) Jump for joy ----------
  ZRO.define('jump-for-joy', {
    label: 'Jump for joy', cat: 'swag', fps: 10, still: 5,
    frames: () => [
      { mouthShape: 'smile', mouth: 2 },
      { dy: 6, sy: .9, K: [[78, 166], [120, 166]], L: La(62, 130, 70, 150), R: Ra(136, 130, 128, 150), mouth: 2, brows: 'up' },
      { dy: 8, sy: .86, K: [[74, 168], [124, 168]], L: La(60, 134, 64, 152), R: Ra(138, 134, 134, 152), mouth: 2, brows: 'up' },
      { lift: 10, sy: 1.1, F: [[88, 184], [110, 184]], L: La(62, 76, 58, 50), R: Ra(136, 76, 140, 50), mouthShape: 'grin', mouth: 4, top: motion(99, 186, 8, 'down') },
      { lift: 36, F: [[72, 168], [126, 168]], K: [[60, 148], [138, 148]], L: La(54, 82, 40, 58), R: Ra(144, 82, 158, 58), mouthShape: 'grin', mouth: 5, shades: 'up', eyes: 'happy', blush: true, top: star(30, 30, 8) + star(172, 28, 7) },
      { lift: 38, F: [[70, 170], [128, 170]], K: [[58, 150], [140, 150]], L: La(52, 80, 36, 56), R: Ra(146, 80, 162, 56), mouthShape: 'grin', mouth: 5, shades: 'up', eyes: 'happy', blush: true, top: star(26, 26, 9, PINK) + star(176, 24, 8, SKY) + sparkle(100, 14, 5) + text(178, 76, 'YAY!', { size: 16, rot: 12 }) },
      { lift: 18, sy: 1.06, F: [[86, 184], [112, 184]], L: La(56, 86, 48, 66), R: Ra(142, 86, 150, 66), mouthShape: 'grin', mouth: 4, top: motion(30, 70, 10, 'up') + motion(168, 70, 10, 'up') },
      { dy: 8, sy: .84, K: [[72, 168], [126, 168]], L: La(56, 116, 46, 128), R: Ra(142, 116, 152, 128), mouthShape: 'grin', mouth: 3, top: motion(52, 186, 9, 'left') + motion(146, 186, 9, 'right') },
      { sy: 1.04, mouthShape: 'smile', mouth: 3, L: La(62, 116, 58, 132), R: Ra(136, 116, 140, 132) },
      { mouthShape: 'smile', mouth: 2, glint: true, top: sparkle(122, 66, 4) },
    ],
  });

  // ---------- 9) Meditating ----------
  ZRO.define('meditating', {
    label: 'Meditating', cat: 'swag', fps: 6, still: 2,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const lift = [14, 16, 18, 19, 18, 16, 14, 13][f], br = f % 4 === 1 || f % 4 === 2 ? 1 : 0;
      const ar = 52 + (f % 4) * 3;
      return {
        lift, dy: br ? -1 : 0, mouthShape: 'smile', mouth: 1.5, mouthW: 4,
        F: [[110, 172], [88, 172]], K: [[48, 168], [150, 168]],
        L: La(60, 136, 56, 160), R: Ra(138, 136, 142, 160),
        back: `<ellipse cx="99" cy="118" rx="${ar}" ry="${ar + 14}" fill="${SKY}" opacity=".18" stroke="${INK}" stroke-width="2.2" stroke-dasharray="5 7"/>` +
          `<ellipse cx="99" cy="118" rx="${ar - 12}" ry="${ar}" fill="none" stroke="${INK}" stroke-width="1.6" stroke-dasharray="3 8" opacity=".6"/>`,
        over: path('M50 156 q4 -6 8 0', { w: 2 }) + path('M140 156 q4 -6 8 0', { w: 2 }),
        top: sparkle(26 + (f % 2) * 4, 60 - f * 3, 3) + sparkle(172 - (f % 2) * 4, 90 - f * 3, 3) + text(99, 22 - (f % 4), 'om', { size: 14, op: f % 4 === 3 ? .4 : 1 }) + (f === 4 ? star(160, 34, 5) : ''),
      };
    }),
  });

  // ---------- 10) Stretching ----------
  ZRO.define('stretching', {
    label: 'Stretching', cat: 'swag', fps: 6, still: 3,
    frames: () => {
      const up = { L: La(76, 66, 96, 38), R: Ra(122, 66, 102, 38) };
      return [
        { mouthShape: 'smile', mouth: 2 },
        { dy: 2, L: La(56, 96, 66, 72), R: Ra(142, 96, 132, 72), mouth: 2 },
        { ...up, dy: -3, sy: 1.04, F: [[86, 180], [112, 180]], mouth: 4, mouthShape: 'o', top: motion(99, 26, 8, 'up') },
        { ...up, dy: -3, sy: 1.05, F: [[86, 180], [112, 180]], mouth: 5, mouthShape: 'o', top: motion(99, 24, 9, 'up') + sparkle(76, 30, 3) },
        { ...up, rot: -11, tilt: -10, mouth: 2, mouthShape: 'flat', F: [[80, 180], [118, 180]], top: path('M150 84 q8 -10 2 -22', { w: 2.4 }) },
        { ...up, rot: -12, tilt: -12, mouth: 2, mouthShape: 'flat', F: [[80, 180], [118, 180]], top: path('M152 84 q8 -10 2 -22', { w: 2.4 }) + text(160, 60, 'mm', { size: 12 }) },
        { ...up, dy: -2, mouth: 3 },
        { ...up, rot: 11, tilt: 10, mouth: 2, mouthShape: 'flat', F: [[80, 180], [118, 180]], top: path('M48 84 q-8 -10 -2 -22', { w: 2.4 }) },
        { ...up, rot: 12, tilt: 12, mouth: 2, mouthShape: 'flat', F: [[80, 180], [118, 180]], top: path('M46 84 q-8 -10 -2 -22', { w: 2.4 }) + text(40, 60, 'mm', { size: 12 }) },
        { dy: 1, L: La(52, 110, 40, 120), R: Ra(146, 110, 158, 120), mouthShape: 'smile', mouth: 3, top: motion(30, 120, 8, 'left') + motion(168, 120, 8, 'right') },
        { mouthShape: 'smile', mouth: 2, glint: true, top: sparkle(122, 66, 4) },
      ];
    },
  });

  // ---------- 11) Yawning ----------
  ZRO.define('yawning', {
    label: 'Yawning', cat: 'swag', fps: 6, still: 4,
    frames: () => [
      { mouth: 2 },
      { shades: 'low', eyes: 'open', mouth: 3, mouthW: 4 },
      { shades: 'up', eyes: 'closed', mouth: 5, mouthW: 5, tilt: -4, dy: -1, L: La(58, 100, 50, 82), R: Ra(140, 100, 148, 82) },
      { shades: 'up', eyes: 'closed', mouth: 7, mouthW: 6, tilt: -8, dy: -3, hy: 74, L: La(56, 80, 46, 54), R: Ra(142, 80, 152, 54), top: text(150, 34, 'yaaawn', { size: 15, rot: -8 }) },
      { shades: 'up', eyes: 'closed', mouth: 8, mouthW: 7, tilt: -9, dy: -4, hy: 73, L: La(54, 78, 42, 50), R: Ra(144, 78, 156, 50), top: text(150, 32, 'yaaawn', { size: 16, rot: -8 }) + sweat(80, 66, .7) },
      { shades: 'up', eyes: 'closed', mouth: 7, mouthW: 6.5, tilt: -8, dy: -3, hy: 74, L: La(56, 80, 44, 54), R: Ra(142, 80, 154, 54), top: text(150, 34, 'yaaawn', { size: 15, rot: -8 }) + sweat(80, 70, .7) },
      { shades: 'low', eyes: 'closed', mouth: 3, mouthW: 4, dy: 2, tilt: 2, L: La(62, 120, 66, 140), R: Ra(136, 120, 132, 140) },
      { shades: 'low', eyes: 'closed', mouthShape: 'wavy', mouthW: 6, dy: 3, tilt: 4, top: text(140, 60, 'mm..', { size: 12 }) },
      { shades: 'low', eyes: 'closed', mouthShape: 'wavy', mouthW: 6, dy: 3, tilt: 5 },
      { shades: 'low', eyes: 'open', mouth: 2, dy: 1, tilt: 2, R: Ra(140, 104, 112, 70) },
      { mouth: 2, R: Ra(140, 104, 112, 74), glint: true },
    ],
  });

  // ---------- 12) Sleeping ----------
  // Lying flat on the floor (whole body rotated -90 around the feet), head on a pillow, belly breathing (sx), snot bubble.
  ZRO.define('sleeping', {
    label: 'Sleeping', cat: 'swag', fps: 5, still: 4,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
      const br = [0, 1, 2, 3, 2, 1, 0, 1, 2, 1][f];
      const bub = [3, 5, 7, 9, 11, 13, 0, 2, 3, 3][f];
      // head lands at stage (37,158); mouth ≈ (42,166) once the head is counter-tilted upright
      const mx = 46, my = 163;
      return {
        rot: -90, dx: 48, lift: 26, sx: 1 + br * .025, tilt: 90, noShadow: true,
        shades: 'up', eyes: 'closed', mouth: 1.4 + br * .5, mouthW: 3,
        F: [[84, 180], [110, 168]], K: [[86, 164], [128, 150]],
        L: La(84, 136, 96, 132), R: Ra(116, 134, 104, 128),
        back: rect(70, 46, 22, 58, { fill: SKY, r: 9, w: 3 }),
        top: shadow(96, 188, 66, .12) + zzz(56, 112, f) + (f % 5 === 2 ? text(130, 112, 'snore', { size: 11, rot: -6 }) : '') +
          (bub ? circle(mx + bub * .8, my - bub * .7, bub, { fill: '#cde9ff', w: 2.2, op: .92 }) + path(`M${n(mx + bub * .8 - bub * .45)} ${n(my - bub * 1.05)} q2 -3 5 -3`, { w: 1.8, stroke: '#fff' }) :
            text(mx + 14, my - 14, 'pop!', { size: 12 }) + burst(mx + 6, my - 4, 6, 12, 6, 2)),
      };
    }),
  });

  // ---------- 13) Coffee ----------
  ZRO.define('coffee', {
    label: 'Coffee', cat: 'swag', fps: 7, still: 0,
    frames: () => {
      const mug = (x, y, r = 0) => G(`translate(${x} ${y}) rotate(${r}) scale(1.35)`, rect(-2, -12, 20, 22, { fill: RED, r: 3, w: 2.6 }) + path('M-2 -6 q-8 0 -8 6 q0 6 8 6', { w: 2.8 }) + text(8, 4, 'Z', { size: 11, fill: '#fff' }));
      const P = [[126, 130, 0, 0], [126, 129, 0, 1], [120, 112, -10, 0], [116, 94, -34, 0], [116, 94, -38, 1], [116, 94, -38, 0], [120, 112, -10, 1], [126, 130, 0, 0], [126, 130, 0, 1], [126, 130, 0, 0]];
      return P.map(([x, y, r, s], i) => {
        const sip = i >= 3 && i <= 5, after = i >= 7;
        return {
          dy: sip ? -1 : 0, tilt: sip ? -10 : after ? 4 : 0, hy: sip ? 74 : 76,
          mouthShape: after ? 'smile' : 'o', mouth: sip ? 0.5 : after ? 3 : 2, mouthW: sip ? 2 : 4, blush: sip || after,
          R: Ra(136, 128, x, y), L: after ? La(62, 120, 82, 128) : undefined,
          over: mug(x + 6, y + (sip ? -1 : 0), r),
          top: (sip ? '' : steam(x + 10, y - 22, i)) + (i === 4 ? text(150, 50, 'sip', { size: 13 }) : '') +
            (i === 8 || i === 9 ? text(150, 56, 'ahh~', { size: 15, rot: -6 }) + sparkle(170, 36, 4) : '') + (i === 5 ? heart(150, 50, .7) : ''),
        };
      });
    },
  });

  // ---------- 14) Noodles ----------
  ZRO.define('noodles', {
    label: 'Noodles', cat: 'swag', fps: 8, still: 3,
    frames: () => {
      const bowl = `<path d="M70 128 H128 Q126 152 99 154 Q72 152 70 128Z" fill="${PAPER}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` +
        path('M73 137 H125', { w: 3, stroke: RED }) + `<ellipse cx="99" cy="128" rx="29" ry="5" fill="#f6dc8f" stroke="${INK}" stroke-width="3"/>`;
      // chopstick hand height (0 = in bowl, 1 = at mouth), noodle length
      const K = [[0, 0], [.4, 1], [1, 1], [1, .7], [1, .4], [1, .15], [1, 0], [.5, 0], [0, 0], [0, 0]];
      const strand = (d) => path(d, { w: 5.5 }) + path(d, { w: 2.6, stroke: '#f6c945' });
      return K.map(([k, len], i) => {
        const hxp = 128 - k * 6, hyp = 124 - k * 34, tipx = hxp - 20, tipy = hyp - 2 + k * 6;
        const slurp = k === 1 && len > 0 && len < 1;
        let nood = '';
        if (k === 1 && len > 0) { const end = 92 + 34 * len; nood = [-4, 0, 4].map((o, j) => strand(`M${n(104 + o * .6)} ${n(88)} q${j % 2 ? 5 : -5} ${n((end - 88) / 3)} 0 ${n((end - 88) / 1.5)} t${n(o - 4)} ${n((end - 88) / 3)}`)).join(''); }
        else if (k > 0) nood = [-4, 0, 4].map((o, j) => strand(`M${n(tipx + o)} ${n(tipy)} q${j % 2 ? 4 : -4} ${n((126 - tipy) / 2)} ${n(o * .5)} ${n(126 - tipy)}`)).join('');
        const sticks = [0, -5].map((o) => path(`M${hxp + 4} ${hyp + o + 3} L${n(tipx)} ${n(tipy + o / 2)}`, { w: 5.5 }) + path(`M${hxp + 4} ${hyp + o + 3} L${n(tipx)} ${n(tipy + o / 2)}`, { w: 2.2, stroke: WOOD })).join('');
        return {
          tilt: k === 1 ? -6 : 3,
          mouth: slurp ? 3 : i >= 7 ? 2 : 3, mouthW: slurp ? 3 : 4, mouthShape: i === 6 || i === 7 ? 'smile' : 'o', blush: slurp,
          L: La(64, 140, 74, 136), R: Ra(142, 120, hxp, hyp),
          over: bowl + nood + sticks + hand([hxp, hyp]),
          top: (k < .5 ? steam(86, 112, i) : '') + (slurp ? text(152, 58, i % 2 ? 'SLURP' : 'slurp', { size: 15, rot: -8 }) + motion(124, 100, 6, 'up') : '') +
            (i === 6 || i === 7 ? heart(152, 50, .7) + sparkle(170, 34, 4) : ''),
        };
      });
    },
  });

  // ---------- 15) Gaming ----------
  ZRO.define('gaming', {
    label: 'Gaming', cat: 'swag', fps: 10, still: 2,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const lean = [-4, -4, -6, -6, 4, 4, 6, 6][f], m = f % 2 ? 3 : 0, cy = 124;
      const pad = `<path d="M76 ${cy - 8} H122 Q134 ${cy - 8} 136 ${cy + 6} Q138 ${cy + 16} 128 ${cy + 14} L118 ${cy + 6} H80 L70 ${cy + 14} Q60 ${cy + 16} 62 ${cy + 6} Q64 ${cy - 8} 76 ${cy - 8}Z" fill="#3a3a44" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` +
        path(`M76 ${cy - 2} v8 M72 ${cy + 2} h8`, { w: 2.6, stroke: '#fff' }) +
        [[118, cy - 2, RED], [124, cy + 3, GREEN], [112, cy + 3, SKY], [118, cy + 8, GOLD]].map(([x, y, c], j) => circle(x, y, j === f % 4 ? 3.6 : 2.6, { fill: j === f % 4 ? '#fff' : c, w: 1.4 })).join('');
      return {
        rot: lean * .5, tilt: lean, dy: f % 2, mouthShape: 'tongue', mouth: 2, mouthX: lean > 0 ? 8 : 3, brows: 'angry',
        L: La(64, 132, 74, 118 + m), R: Ra(134, 132, 122, 121 - m),
        mid: '', over: pad,
        top: path(`M${f % 2 ? 54 : 140} 112 l${f % 2 ? -6 : 6} -4 M${f % 2 ? 54 : 140} 120 l${f % 2 ? -8 : 8} 0`, { w: 2.4 }) +
          (f >= 4 ? text(150, 50, f >= 6 ? 'COMBO!' : 'x3', { size: f >= 6 ? 15 : 13, rot: -10 }) : '') + (f === 6 || f === 7 ? star(172, 26, 6) : '') + (f % 4 === 3 ? sweat(78, 54, .8) : ''),
      };
    }),
  });

  // ---------- 16) Vibing ----------
  ZRO.define('vibing', {
    label: 'Vibing', cat: 'swag', fps: 8, still: 1,
    frames: () => [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
      const beat = f % 2 === 0, dy = beat ? 4 : 0, side = f % 4 < 2 ? -1 : 1;
      const snapR = f % 4 === 0;
      return {
        dy, rot: side * 3, tilt: side * 10 + (beat ? 4 : 0), mouthShape: 'smile', mouth: beat ? 3 : 2, mouthX: 5 + side * 2,
        K: beat ? [[80, 164], [118, 164]] : undefined,
        head: headphones(99, 76 + dy),
        L: side < 0 ? La(56, 110, 62, 86) : La(64, 124, 70, 140),
        R: side > 0 ? Ra(142, 110, 136, 86) : Ra(134, 124, 128, 140),
        top: note(28, 70 - (f % 4) * 10, 1, 1 - (f % 4) * .22) + dnote(150, 60 - ((f + 2) % 4) * 10, 1, 1 - ((f + 2) % 4) * .22) + note(168, 120 - ((f + 1) % 4) * 9, .8, 1 - ((f + 1) % 4) * .22) +
          (snapR || f % 4 === 2 ? burst(side > 0 ? 140 + side * 0 : 58, 80 + (beat ? 4 : 0), 8, 13, 5, 2.2) : ''),
      };
    }),
  });

  // ---------- 17) Guitar solo ----------
  ZRO.define('guitar-solo', {
    label: 'Guitar solo', cat: 'swag', fps: 10, still: 4,
    frames: () => {
      const guitar = (dy, sp) => G(`translate(0 ${dy})`,
        path('M118 140 L42 98', { w: 9 }) + path('M118 140 L42 98', { w: 5, stroke: WOOD }) +
        `<path d="M36 90 l10 -2 l4 10 l-8 4z" fill="${INK}"/>` +
        `<path d="M100 126 q10 -12 22 -4 q8 -6 16 2 q8 10 -2 20 q4 10 -8 14 q-14 8 -24 -4 q-12 -4 -6 -14 q-6 -8 2 -14z" fill="${RED}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` +
        rect(112, 136, 12, 5, { fill: INK, w: 1, r: 1, rot: 30 }) + circle(130, 152, 2.5, { fill: GOLD, w: 1.2 }) +
        (sp ? path('M106 132 L126 146', { w: 1.6, stroke: '#fff' }) : ''));
      const P = [
        { dy: 0, sr: 0, fret: [60, 108] }, { dy: 3, sr: 1, fret: [60, 108] }, { dy: 6, sr: 0, fret: [70, 114] }, { dy: 3, sr: 1, fret: [70, 114] },
        { dy: 8, sr: 0, fret: [52, 104], rot: -8, solo: 1 }, { dy: 8, sr: 1, fret: [52, 104], rot: -9, solo: 1 }, { dy: 8, sr: 0, fret: [48, 102], rot: -8, solo: 1 }, { dy: 8, sr: 1, fret: [48, 102], rot: -9, solo: 1 },
        { dy: 4, sr: 0, fret: [64, 110], kick: 1 }, { dy: 1, sr: 1, fret: [64, 110] },
      ];
      return P.map((p, i) => {
        const strum = p.sr ? [118, 132] : [114, 150];
        return {
          dy: p.dy, rot: p.rot || 0, tilt: p.solo ? -14 : (i % 2 ? 8 : -4), hy: p.solo ? 74 : 76,
          mouthShape: p.solo ? 'grin' : 'o', mouth: p.solo ? 4 : 3, brows: p.solo ? 'angry' : undefined,
          F: p.kick ? [[70, 180], [132, 168]] : [[72, 180], [128, 180]], K: [[66, 162 + p.dy / 2], [134, 162 + p.dy / 2]],
          L: La(56, 116, p.fret[0], p.fret[1] - p.dy * 0), R: Ra(142, 128, strum[0], strum[1]),
          over: guitar(p.dy, p.sr) + hand([p.fret[0], p.fret[1] + p.dy]) + hand([strum[0], strum[1] + p.dy]),
          top: motion(strum[0] + 24, strum[1] + p.dy - 4, 8, p.sr ? 'up' : 'down') + note(160, 64 - (i % 3) * 10, 1, 1 - (i % 3) * .25) +
            (p.solo ? path(`M${150 + (i % 2) * 6} 20 l-8 14 h8 l-8 16`, { w: 3, stroke: GOLD }) + path(`M${150 + (i % 2) * 6} 20 l-8 14 h8 l-8 16`, { w: 1, stroke: INK }) + sparkle(30, 40, 5) + text(176, 112, '!!', { size: 18 }) : ''),
        };
      });
    },
  });

  // ---------- 18) Basketball ----------
  ZRO.define('basketball', {
    label: 'Basketball', cat: 'swag', fps: 10, still: 8,
    frames: () => {
      const ball = (x, y, sq = 1) => G(`translate(${n(x)} ${n(y)}) scale(${n(1 / sq)} ${n(sq)})`, `<circle r="10" fill="${ORANGE}" stroke="${INK}" stroke-width="3"/>` + path('M-10 0 H10 M0 -10 V10 M-7 -7 Q-2 0 -7 7 M7 -7 Q2 0 7 7', { w: 1.8 }));
      const hoop = (swish) => rect(160, 14, 32, 22, { fill: PAPER, w: 3 }) + rect(170, 22, 12, 9, { fill: 'none', w: 2 }) +
        path(`M162 38 H190 M164 38 l4 ${swish ? 16 : 12} M176 38 v${swish ? 18 : 14} M188 38 l-4 ${swish ? 16 : 12} M166 44 H186 M168 50 H184`, { w: 2 }) + path('M160 38 H192', { w: 4, stroke: RED });
      const D = [
        { b: [146, 140], h: [144, 130], dy: 2 }, { b: [148, 166], h: [146, 134], dy: 3 }, { b: [150, 180, .72], h: [146, 140], dy: 4, thud: 1 }, { b: [148, 158], h: [146, 136], dy: 3 },
        { b: [146, 140], h: [144, 128], dy: 2 }, { b: [150, 178, .78], h: [146, 140], dy: 4, thud: 1 },
      ];
      const frames = D.map((d) => ({
        dy: d.dy, tilt: 4, mouthShape: 'smile', mouth: 2, K: [[78, 166], [120, 166]],
        F: [[78, 180], [122, 180]],
        R: Ra(146, 118, d.h[0], d.h[1]), L: La(58, 120, 62, 136),
        top: ball(d.b[0], d.b[1] + (d.b[2] ? 0 : 0), d.b[2] || 1) + hoop(0) + (d.thud ? motion(150, 196, 6, 'left') + path('M138 192 l-5 2 M162 192 l5 2', { w: 2.2 }) : ''),
      }));
      frames.push(
        { dy: 8, sy: .92, K: [[72, 168], [126, 168]], F: [[78, 180], [122, 180]], L: La(70, 132, 92, 126), R: Ra(128, 132, 108, 126), mouth: 2, brows: 'angry', top: ball(100, 122) + hoop(0) },
        { lift: 10, sy: 1.06, F: [[88, 184], [110, 184]], L: La(80, 76, 92, 50), R: Ra(126, 76, 110, 48), mouth: 2, tilt: -6, top: ball(101, 28) + hoop(0) + motion(99, 192, 6, 'down') },
        { lift: 18, F: [[88, 182], [112, 186]], L: La(84, 74, 104, 48), R: Ra(132, 70, 126, 40), mouth: 3, tilt: -8, top: ball(146, 18) + hoop(0) + motion(130, 28, 8, 'left') },
        { lift: 4, L: La(84, 76, 102, 52), R: Ra(134, 72, 128, 46), mouth: 3, tilt: -10, top: ball(176, 32) + hoop(1) + text(54, 52, 'SWISH!', { size: 16, rot: -8 }) },
        { mouthShape: 'grin', mouth: 4, L: La(62, 120, 66, 136), R: Ra(146, 96, 144, 70), tilt: 4, top: hoop(0) + ball(176, 60) + sparkle(150, 54, 4) + text(56, 46, '+3', { size: 18 }) },
        { mouthShape: 'grin', mouth: 4, L: La(62, 120, 66, 136), R: Ra(146, 94, 146, 68), tilt: 6, dy: 1, top: hoop(0) + ball(172, 182, .8) + sparkle(36, 30, 5) + text(56, 46, '+3', { size: 18 }) },
      );
      return frames;
    },
  });

  // ---------- 19) Money rain ----------
  ZRO.define('money-rain', {
    label: 'Make it rain', cat: 'swag', fps: 9, still: 2,
    frames: () => {
      const seeds = [[28, 0, 20, 1], [62, 40, -30, 0], [150, 14, 40, 0], [176, 70, -15, 1], [44, 100, 10, 0], [136, 120, 25, 0], [20, 150, -35, 1], [180, 140, 30, 1], [100, 10, -10, 0], [12, 60, 15, 1]];
      return [0, 1, 2, 3, 4, 5, 6, 7].map((f) => {
        const flick = f % 2 === 0;
        const fall = (front) => seeds.filter((q) => q[3] === front).map(([x, y0, r], j) => { const y = (y0 + f * 22) % 176 + 6; return bill(x + Math.sin((f + j) * 1.3) * 6, y, r + (f % 2 ? 25 : -10) * (j % 2 ? 1 : -1), 1, 1.35); }).join('');
        const hand = flick ? [150, 84] : [146, 106];
        return {
          dy: flick ? -1 : 1, tilt: 6, mouthShape: 'grin', mouth: 3, mouthX: 7, glint: f === 4,
          L: La(60, 124, 72, 128), R: Ra(146, 112, hand[0], hand[1]),
          over: G('translate(0 0)', rect(62, 118 + (flick ? -1 : 1), 26, 14, { fill: GREEN, w: 2.6, r: 2 }) + rect(62, 122 + (flick ? -1 : 1), 26, 3, { fill: GOLD, w: 0, r: 0 })) +
            (flick ? bill(hand[0] + 8, hand[1] - 16, -30) : bill(hand[0] + 2, hand[1] - 2, 70)),
          back: fall(0),
          top: fall(1) + (flick ? motion(hand[0] + 4, hand[1] - 28, 10, 'up') : '') + (f % 4 === 1 ? text(168, 150, 'cha-ching', { size: 11, rot: -12 }) : ''),
        };
      });
    },
  });

  // ---------- 20) Bling ----------
  ZRO.define('bling', {
    label: 'Bling', cat: 'swag', fps: 7, still: 8,
    frames: () => {
      const cloth = (x, y) => `<path d="M${x - 8} ${y - 4} q8 -6 16 0 q2 8 -4 12 q-8 2 -12 -4z" fill="${SKY}" stroke="${INK}" stroke-width="2.5" stroke-linejoin="round"/>`;
      const pol = (x, k) => ({ shades: 'on', mouthShape: 'flat', mouth: 2, tilt: -4, R: Ra(140, 100, x, 76), over: cloth(x, 76), top: path(`M${x + (k ? 12 : -12)} 62 l${k ? 6 : -6} -3`, { w: 2.2 }) + text(k ? 54 : 150, 56, 'squeak', { size: 10, rot: k ? 10 : -10 }) });
      const big = (s, o) => star(99, 99, 7 * s) + sparkle(120, 92, 4 * s) + sparkle(80, 118, 3 * s) + (o ? burst(99, 99, 14, 22, 8, 2.4) : '');
      return [
        { mouthShape: 'smile', mouth: 2 },
        pol(112, 0), pol(88, 1), pol(112, 0), pol(88, 1),
        { R: Ra(136, 104, 104, 70), glint: true, mouthShape: 'smile', mouth: 2, top: sparkle(84, 62, 5) + sparkle(116, 62, 4) },
        { R: Ra(140, 120, 108, 102), tilt: 6, mouthShape: 'smile', mouth: 2, dy: 0, top: big(.8, 0) },
        { R: Ra(140, 120, 110, 102), tilt: 8, dy: -1, mouthShape: 'grin', mouth: 3, glint: true, over: big(1.1, 1), top: sparkle(160, 40, 6) + sparkle(40, 60, 4) },
        { R: Ra(140, 120, 110, 102), tilt: 8, dy: -1, mouthShape: 'grin', mouth: 3, glint: true, over: big(1.3, 1), top: star(160, 40, 6) + star(40, 60, 5) + text(158, 80, 'bling', { size: 15, rot: -8 }) },
        { R: Ra(140, 120, 110, 102), tilt: 8, mouthShape: 'smile', mouth: 3, over: big(.9, 0), top: sparkle(160, 40, 4) + text(158, 80, 'bling', { size: 14, rot: -8 }) },
        { mouthShape: 'smile', mouth: 2, glint: true, top: sparkle(122, 66, 4) },
      ];
    },
  });

  // ---------- 21) Selfie ----------
  ZRO.define('selfie', {
    label: 'Selfie', cat: 'swag', fps: 8, still: 3,
    frames: () => {
      const phone = (x, y) => rect(x - 9, y - 26, 18, 30, { fill: INK, r: 4, w: 3 }) + circle(x - 3, y - 20, 2.4, { fill: '#555', w: 1 }) + circle(x + 3, y - 20, 1.4, { fill: '#ffef9a', w: .8 });
      const peace = (x, y) => finger(x - 2, y - 5, x - 7, y - 17) + finger(x + 3, y - 5, x + 7, y - 17);
      const flash = (x, y, s) => `<circle cx="${x}" cy="${y}" r="${n(20 * s)}" fill="#fff6c9" opacity=".85"/>` + burst(x, y, 12 * s, 26 * s, 10, 3);
      const up = Ra(150, 84, 158, 60);
      return [
        { mouthShape: 'smile', mouth: 2, R: Ra(138, 124, 134, 136), top: phone(138, 146) },
        { R: Ra(146, 104, 150, 86), mouth: 2, tilt: 4, top: phone(154, 82) },
        { R: up, L: La(60, 98, 72, 76), tilt: 10, mouth: 1.5, mouthW: 3, mouthX: 8, over: peace(72, 76), top: phone(162, 56) },
        { R: up, L: La(60, 98, 72, 76), tilt: 10, mouth: 1.5, mouthW: 3, mouthX: 8, over: peace(72, 76), top: phone(162, 56) + flash(162, 38, 1.1) + text(150, 104, 'CLICK', { size: 13, rot: -8 }) },
        { R: up, L: La(60, 98, 72, 76), tilt: 10, mouth: 1.5, mouthW: 3, mouthX: 8, over: peace(72, 76), top: phone(162, 56) + flash(162, 38, .6) },
        { R: up, L: La(60, 118, 66, 132), tilt: -2, mouth: 2, dy: 1, top: phone(162, 56) },
        { R: up, L: La(56, 96, 58, 74), tilt: -8, mouthShape: 'tongue', mouth: 2, mouthX: 3, shades: 'low', eyes: 'wink', over: peace(58, 74), top: phone(162, 56) },
        { R: up, L: La(56, 96, 58, 74), tilt: -8, mouthShape: 'tongue', mouth: 2, mouthX: 3, shades: 'low', eyes: 'wink', over: peace(58, 74), top: phone(162, 56) + flash(162, 38, 1.1) + text(150, 104, 'CLICK', { size: 13, rot: 8 }) },
        { R: Ra(146, 104, 146, 92), mouthShape: 'smile', mouth: 2, tilt: 4, top: phone(150, 88) + heart(176, 64, .7) + heart(168, 44, .5) + text(170, 120, '+99', { size: 12 }) },
        { R: Ra(146, 104, 146, 92), mouthShape: 'smile', mouth: 2, tilt: 4, dy: 1, top: phone(150, 89) + heart(178, 52, .8) + heart(164, 30, .6) + text(170, 120, '+99', { size: 12 }) },
      ];
    },
  });

  // ---------- 22) Wizard ----------
  ZRO.define('wizard', {
    label: 'Wizard', cat: 'swag', fps: 8, still: 5,
    frames: () => {
      const hat = (hx, hy) => `<path d="M${hx - 22} ${hy - 11} Q${hx - 6} ${hy - 30} ${hx + 6} ${hy - 58} Q${hx + 10} ${hy - 30} ${hx + 22} ${hy - 11}Z" fill="${PURPLE}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` +
        `<ellipse cx="${hx}" cy="${hy - 11}" rx="27" ry="5" fill="${PURPLE}" stroke="${INK}" stroke-width="3.5"/>` + star(hx - 4, hy - 26, 4.5) + star(hx + 5, hy - 40, 3.2);
      const wand = (h, tip) => path(`M${h[0]} ${h[1]} L${tip[0]} ${tip[1]}`, { w: 7 }) + path(`M${h[0]} ${h[1]} L${tip[0]} ${tip[1]}`, { w: 3, stroke: WOOD }) + star(tip[0], tip[1], 6);
      const W = [
        { h: [136, 130], t: [150, 112], dy: 0 }, { h: [138, 128], t: [156, 114], dy: 1 },
        { h: [130, 74], t: [118, 50], dy: -2, wind: 1 }, { h: [124, 64], t: [104, 46], dy: -3, wind: 1 },
        { h: [154, 102], t: [176, 90], dy: 2, cast: 0 }, { h: [156, 100], t: [180, 88], dy: 1, cast: 1 }, { h: [156, 100], t: [180, 88], dy: 1, cast: 2 }, { h: [154, 102], t: [178, 90], dy: 1, cast: 3 },
        { h: [140, 124], t: [156, 108], dy: 0, after: 1 }, { h: [138, 128], t: [154, 112], dy: 0, after: 1 },
      ];
      return W.map((w, i) => {
        const dy = w.dy, hy = 76 + dy;
        const fx = w.cast != null ? [0, 1, 2, 3].map((k) => { const d = (w.cast + k) % 4; return star(150 - d * 30, 70 - d * 14 + (k % 2) * 30, 7 - d) ; }).join('') + burst(w.t[0], w.t[1], 8, 15, 8, 2.4) : '';
        return {
          dy, hx: 99, tilt: w.wind ? -8 : w.cast != null ? 6 : 0, mouthShape: w.cast != null ? 'grin' : w.after ? 'smile' : 'o', mouth: w.cast != null ? 4 : 2,
          brows: w.wind ? 'angry' : undefined, head: hat(99, hy),
          R: Ra(w.cast != null ? 146 : 140, w.wind ? 84 : 108, w.h[0], w.h[1] - dy), L: w.cast != null ? La(56, 96, 50, 78) : La(64, 124, 70, 140),
          back: w.wind ? '' : '',
          top: wand([w.h[0], w.h[1]], w.t) + fx + (w.wind ? path(`M${w.t[0] - 20} ${w.t[1] + 10} q-10 -20 10 -30`, { w: 2.4, dash: '4 5' }) + sparkle(w.t[0] - 12, w.t[1] - 10, 3) : '') +
            (w.after ? sparkle(40 + i * 4, 40 + (i % 2) * 20, 4) + sparkle(160, 140 - i * 4, 3) + star(30, 100 + (i % 2) * 10, 4) : '') + (i === 5 ? text(60, 40, 'zap!', { size: 14, rot: -10 }) : '') + (i === 0 || i === 1 ? sparkle(w.t[0] + 8, w.t[1] - 8 - i * 4, 3) : ''),
        };
      });
    },
  });

  // ---------- 23) Superhero ----------
  ZRO.define('superhero', {
    label: 'Superhero', cat: 'swag', fps: 8, still: 2,
    frames: () => {
      const capes = [
        'M76 100 Q40 120 30 150 Q22 168 18 180 Q34 172 44 182 Q56 172 66 184 Q76 174 86 180 L122 100Z',
        'M76 100 Q38 116 26 142 Q18 160 12 170 Q28 166 38 176 Q52 166 62 180 Q74 172 86 180 L122 100Z',
        'M76 100 Q42 122 34 154 Q28 172 26 184 Q40 174 50 184 Q60 174 70 184 Q80 176 88 180 L122 100Z',
        'M76 100 Q36 112 22 136 Q12 152 8 162 Q24 160 32 172 Q48 162 58 176 Q72 170 86 180 L122 100Z',
      ];
      const emblem = `<path d="M86 112 H112 L104 132 H94Z" fill="${GOLD}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` + text(99, 126, 'Z', { size: 13 });
      const hips = { L: La(56, 122, 82, 138), R: Ra(142, 122, 116, 138) };
      return [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((f) => {
        const flyUp = f === 6 || f === 7, ready = f === 5, land = f === 8;
        const pose = flyUp ? { R: Ra(138, 72, 136, 42), L: La(64, 124, 70, 140), lift: f === 6 ? 18 : 28, F: [[90, 184], [104, 176]], K: [[86, 168], [112, 164]] }
          : ready ? { dy: 8, sy: .92, K: [[76, 166], [122, 166]], ...hips } : land ? { dy: 6, sy: .94, ...hips, K: [[76, 166], [122, 166]] } : { ...hips, sy: 1.02 };
        return {
          ...pose, tilt: -5, hy: 75, mouthShape: 'smile', mouth: 2, mouthX: 6, glint: f === 2 || f === 3,
          back: `<path d="${capes[f % 4]}" fill="${RED}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>`,
          mid: emblem,
          top: motion(186, 60 + (f % 2) * 30, 12, 'left') + motion(176, 140 - (f % 2) * 20, 10, 'left') + (f === 2 ? sparkle(122, 64, 6) : f === 3 ? star(124, 62, 6) : '') +
            (flyUp ? motion(99, 190 - (f === 6 ? 20 : 30), 10, 'down') + text(160, 30, 'UP!', { size: 15 }) : '') + (land ? motion(60, 188, 8, 'left') + motion(140, 188, 8, 'right') : ''),
        };
      });
    },
  });

  // ---------- 24) King ----------
  ZRO.define('king', {
    label: 'King', cat: 'swag', fps: 6, still: 0,
    frames: () => {
      const crown = (hx, hy, g) => `<path d="M${hx - 15} ${hy - 12} L${hx - 18} ${hy - 32} L${hx - 8} ${hy - 22} L${hx} ${hy - 36} L${hx + 8} ${hy - 22} L${hx + 18} ${hy - 32} L${hx + 15} ${hy - 12}Z" fill="${GOLD}" stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"/>` +
        circle(hx, hy - 18, 2.6, { fill: RED, w: 1.6 }) + circle(hx - 10, hy - 16, 2, { fill: SKY, w: 1.4 }) + circle(hx + 10, hy - 16, 2, { fill: GREEN, w: 1.4 }) + (g ? sparkle(hx + 22, hy - 38, 4) : '');
      const robe = `<path d="M74 100 Q50 140 40 186 H158 Q148 140 124 100Z" fill="${RED}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>` + path('M42 182 H156', { w: 6, stroke: PAPER }) + path('M42 182 H156', { w: 2, stroke: INK, dash: '1 9' });
      const collar = `<path d="M72 100 Q99 114 126 100 Q128 108 122 112 Q99 124 76 112 Q70 108 72 100Z" fill="${PAPER}" stroke="${INK}" stroke-width="3"/>` + [82, 92, 106, 116].map((x) => circle(x, 108, 1.4, { fill: INK, w: 0 })).join('');
      const scepter = (x, y) => path(`M${x} ${y - 30} L${x} ${y + 44}`, { w: 8 }) + path(`M${x} ${y - 30} L${x} ${y + 44}`, { w: 4, stroke: GOLD }) + circle(x, y - 34, 7, { fill: GOLD, w: 3 }) + star(x, y - 34, 4, RED);
      const S = [
        { sc: [146, 120], wave: 0 }, { sc: [146, 120], wave: 1 }, { sc: [146, 120], wave: 2 }, { sc: [146, 120], wave: 1 }, { sc: [146, 120], wave: 2 }, { sc: [146, 120], wave: 0 },
        { sc: [146, 108], tap: 0 }, { sc: [146, 128], tap: 1 }, { sc: [146, 128], tap: 2 }, { sc: [146, 120], wave: 0, glint: 1 },
      ];
      return S.map((s, i) => {
        const wv = s.wave;
        const L = wv === 1 ? La(58, 92, 62, 68) : wv === 2 ? La(58, 92, 50, 70) : La(62, 122, 80, 138);
        return {
          tilt: -6, hy: 75, mouthShape: 'smile', mouth: 2, mouthX: 6, glint: !!s.glint || s.tap === 1,
          L, R: Ra(144, 118, s.sc[0], s.sc[1]),
          back: robe, mid: collar, head: crown(99, 75, i === 9 || i === 3),
          over: scepter(s.sc[0], s.sc[1]),
          top: (wv ? path(`M${wv === 1 ? 52 : 40} 60 l-6 -4 M${wv === 1 ? 52 : 40} 70 l-8 0`, { w: 2.2 }) : '') +
            (s.tap === 1 ? burst(146, 174, 6, 14, 6, 2.4) + text(170, 150, 'TAP', { size: 12 }) : s.tap === 2 ? burst(146, 174, 10, 16, 6, 2) : '') +
            (s.tap === 1 || s.tap === 2 ? sparkle(146, 76 - s.tap * 4, 6) : '') + (wv === 2 ? text(40, 40, 'peasants!', { size: 11, rot: -8, anchor: 'start' }) : ''),
        };
      });
    },
  });

  // ---------- 25) Ninja ----------
  ZRO.define('ninja', {
    label: 'Ninja', cat: 'swag', fps: 10, still: 2,
    frames: () => {
      const band = (hx, hy, f) => path(`M${hx - 17} ${hy - 9} Q${hx} ${hy - 15} ${hx + 17} ${hy - 9}`, { w: 9 }) + path(`M${hx - 17} ${hy - 9} Q${hx} ${hy - 15} ${hx + 17} ${hy - 9}`, { w: 4.5, stroke: RED }) +
        path(`M${hx - 17} ${hy - 9} q-10 ${f % 2 ? -6 : 2} -20 ${f % 2 ? -2 : 6} M${hx - 17} ${hy - 9} q-8 ${f % 2 ? 4 : 10} -18 ${f % 2 ? 10 : 16}`, { w: 7 }) +
        path(`M${hx - 17} ${hy - 9} q-10 ${f % 2 ? -6 : 2} -20 ${f % 2 ? -2 : 6} M${hx - 17} ${hy - 9} q-8 ${f % 2 ? 4 : 10} -18 ${f % 2 ? 10 : 16}`, { w: 3, stroke: RED });
      const seal = { L: La(70, 126, 96, 112), R: Ra(128, 126, 102, 112) };
      const stance = { F: [[66, 180], [132, 180]], K: [[62, 160], [136, 160]], dy: 8 };
      const log = `<path d="M70 150 H128 Q134 150 134 166 Q134 182 128 182 H70Z" fill="${WOOD}" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/><ellipse cx="70" cy="166" rx="8" ry="16" fill="#e7b57e" stroke="${INK}" stroke-width="3.5"/>` + path('M66 160 q4 6 0 12 M84 158 H110 M92 174 H124', { w: 2 });
      const shuriken = (x, y, r) => G(`translate(${x} ${y}) rotate(${r})`, `<path d="M0 -10 L3 -3 L10 0 L3 3 L0 10 L-3 3 L-10 0 L-3 -3Z" fill="#9aa4ad" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/><circle r="2" fill="${INK}"/>`);
      const gone = { sx: .02, sy: .02, noShadow: true };
      return [
        { ...stance, ...seal, brows: 'angry', mouthShape: 'flat', mouth: 2 },
        { ...stance, ...seal, dy: 9, brows: 'angry', mouthShape: 'flat', mouth: 2, tilt: 2 },
        { ...stance, ...seal, dy: 10, brows: 'angry', mouthShape: 'flat', mouth: 2, glint: true, top: text(150, 50, '!', { size: 24 }) + sparkle(124, 66, 4) },
        { ...stance, ...seal, dy: 10, brows: 'angry', mouthShape: 'flat', mouth: 2, top: puff(99, 120, 1.6) + puff(70, 160, 1, .95) + puff(130, 160, 1, .95) + text(99, 124, 'POOF', { size: 16 }) },
        { ...gone, top: puff(99, 128, 2) + puff(64, 160, 1.2) + puff(136, 160, 1.2) + text(99, 130, 'POOF', { size: 18 }) },
        { ...gone, top: shadow(99, 186, 30) + log + puff(60, 120, 1, .7) + puff(140, 110, .9, .7) + puff(99, 70, .8, .5) },
        { ...gone, top: shadow(99, 186, 30) + log + puff(46, 100, .7, .4) + puff(150, 90, .6, .4) + text(99, 110, '?', { size: 20 }) },
        { ...gone, top: shadow(99, 186, 30) + log + text(99, 110, '?', { size: 20 }) + puff(170, 40, .8) },
        { ...stance, R: Ra(146, 90, 160, 70), L: La(56, 120, 60, 128), dy: 6, brows: 'angry', mouthShape: 'smile', mouth: 2, tilt: 6, dx: 0,
          top: puff(160, 60, .9, .6) + puff(40, 160, .7, .5) + shuriken(176, 40, 0) },
        { ...stance, R: Ra(146, 96, 168, 92), L: La(56, 120, 60, 128), dy: 8, brows: 'angry', mouthShape: 'grin', mouth: 3, tilt: 4,
          top: shuriken(70, 40, 30) + motion(90, 40, 12, 'right') + puff(160, 60, .6, .3) },
        { ...stance, R: Ra(146, 110, 156, 118), L: La(56, 120, 60, 128), dy: 8, brows: 'angry', mouthShape: 'smile', mouth: 2, tilt: 4,
          top: shuriken(30, 44, 60) + motion(48, 44, 12, 'right') },
        { ...stance, ...seal, dy: 8, brows: 'angry', mouthShape: 'smile', mouth: 2, glint: true, top: sparkle(124, 66, 4) },
      ].map((p, i) => ({ ...p, head: p.sx ? '' : band(99, 76 + (p.dy || 0), i) }));
    },
  });
})();
