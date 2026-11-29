// ---- Zro frame-by-frame animation engine ----
// Every animation is a list of hand-posed frames played at a fixed frame rate (no tweening), plus
// "line boil": the pencil-wobble filter changes seed each frame, like redrawn cartoon cels.
// Markup is built only from constants, numbers and app config, never from user text.
const ZRO = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const reduce = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
  const INK = '#111', PAPER = '#fffdf6', GOLD = '#f2c14e';
  const n = (v) => Math.round(v * 10) / 10;
  let uid = 0;

  // ---------- drawing helpers (shared with animation packs via ZRO.h) ----------
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const h = {
    INK, PAPER, GOLD, RED: '#e5484d', BLUE: '#3b82f6', GREEN: '#2fbf71', PINK: '#ff5fa2', SKY: '#62d6ff', n, esc,
    tube: (d, w = 9) => `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${w + 7}" stroke-linecap="round" stroke-linejoin="round"/>` +
      `<path d="${d}" fill="none" stroke="${PAPER}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`,
    path: (d, o = {}) => `<path d="${d}" fill="${o.fill || 'none'}" stroke="${o.stroke || INK}" stroke-width="${o.w ?? 3}" stroke-linecap="round" stroke-linejoin="round"${o.op != null ? ` opacity="${n(o.op)}"` : ''}${o.dash ? ` stroke-dasharray="${o.dash}"` : ''}/>`,
    circle: (cx, cy, r, o = {}) => `<circle cx="${n(cx)}" cy="${n(cy)}" r="${n(r)}" fill="${o.fill || PAPER}" stroke="${o.stroke || INK}" stroke-width="${o.w ?? 3}"${o.op != null ? ` opacity="${n(o.op)}"` : ''}/>`,
    rect: (x, y, w, hh, o = {}) => `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(hh)}" rx="${o.r ?? 3}" fill="${o.fill || PAPER}" stroke="${o.stroke || INK}" stroke-width="${o.w ?? 3}"${o.rot ? ` transform="rotate(${o.rot} ${n(x + w / 2)} ${n(y + hh / 2)})"` : ''}${o.op != null ? ` opacity="${n(o.op)}"` : ''}/>`,
    text: (x, y, s, o = {}) => `<text x="${n(x)}" y="${n(y)}" text-anchor="${o.anchor || 'middle'}" font-family="${o.mono ? 'ui-monospace,monospace' : 'ui-rounded,system-ui,sans-serif'}" font-weight="${o.weight || 900}" font-size="${o.size || 14}" fill="${o.fill || INK}"${o.rot ? ` transform="rotate(${o.rot} ${n(x)} ${n(y)})"` : ''}${o.op != null ? ` opacity="${n(o.op)}"` : ''}>${esc(s)}</text>`,
    sparkle: (x, y, s = 4, c = INK) => `<path d="M${n(x)} ${n(y - s)} V${n(y + s)} M${n(x - s)} ${n(y)} H${n(x + s)}" stroke="${c}" stroke-width="2.4" stroke-linecap="round"/>`,
    star: (x, y, r = 6, fill = GOLD) => { const pts = []; for (let i = 0; i < 10; i++) { const a = Math.PI / 5 * i - Math.PI / 2, rr = i % 2 ? r * .45 : r; pts.push(`${n(x + Math.cos(a) * rr)},${n(y + Math.sin(a) * rr)}`); } return `<polygon points="${pts.join(' ')}" fill="${fill}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>`; },
    heart: (x, y, s = 1, fill = '#ff5fa2') => `<path transform="translate(${n(x)} ${n(y)}) scale(${n(s)})" d="M0 4 C-2 -2 -10 -1 -9 5 C-8 10 -2 13 0 16 C2 13 8 10 9 5 C10 -1 2 -2 0 4Z" fill="${fill}" stroke="${INK}" stroke-width="${n(2.2 / s)}" stroke-linejoin="round"/>`,
    motion: (x, y, len = 10, dir = 'left', c = INK) => { const dx = dir === 'left' ? -1 : dir === 'right' ? 1 : 0, dy = dir === 'up' ? -1 : dir === 'down' ? 1 : 0;
      return [0, 6, 12].map((o, i) => `<path d="M${n(x + (dy ? o - 6 : 0))} ${n(y + (dx ? o - 6 : 0))} l${n(dx * len * (1 - i * .2))} ${n(dy * len * (1 - i * .2))}" stroke="${c}" stroke-width="2.2" stroke-linecap="round"/>`).join(''); },
    // speech bubble with tail pointing to (tx,ty)
    bubble: (x, y, w, hh, tx, ty, o = {}) => { const r = 8, bx = Math.min(Math.max(tx, x + 12), x + w - 12), up = ty < y;
      const tail = up ? `M${n(bx - 6)} ${n(y)} L${n(tx)} ${n(ty)} L${n(bx + 6)} ${n(y)}` : `M${n(bx - 6)} ${n(y + hh)} L${n(tx)} ${n(ty)} L${n(bx + 6)} ${n(y + hh)}`;
      return `<path d="${tail}" fill="${o.fill || PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
        `<rect x="${n(x)}" y="${n(y)}" width="${n(w)}" height="${n(hh)}" rx="${r}" fill="${o.fill || PAPER}" stroke="${INK}" stroke-width="3"/>` +
        `<path d="M${n(bx - 4.5)} ${n(up ? y + 1.5 : y + hh - 1.5)} H${n(bx + 4.5)}" stroke="${o.fill || PAPER}" stroke-width="3.2"/>`; },
    thought: (cx, cy, o = {}) => `<path transform="translate(${n(cx - 164)} ${n(cy - 30)})" d="M144 30 q-2 -13 12 -13 q6 -9 17 -3 q13 -2 14 10 q9 7 0 15 q-3 9 -15 6 q-8 7 -17 1 q-13 3 -13 -9 q-7 -5 2 -7z" fill="${o.fill || PAPER}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`,
    zzz: (x, y, f) => [0, 1, 2].map((i) => { const ph = (f + i * 2) % 6; return h.text(x + i * 9 + ph * 2, y - ph * 7, 'z', { size: 10 + i * 3, op: 1 - ph / 6 }); }).join(''),
    sweat: (x, y, s = 1) => `<path transform="translate(${n(x)} ${n(y)}) scale(${n(s)})" d="M0 0 C-4 6 -4 10 0 10 C4 10 4 6 0 0Z" fill="${'#9fd8ff'}" stroke="${INK}" stroke-width="2"/>`,
    // simple agent badge (monogram square) like the app's agent avatars
    agent: (x, y, letter, dot = '#62d6ff', s = 24) => `<rect x="${n(x)}" y="${n(y)}" width="${s}" height="${s}" rx="${n(s * .3)}" fill="${INK}"/><circle cx="${n(x + s * .8)}" cy="${n(y + s * .2)}" r="${n(s * .12)}" fill="${dot}"/>` +
      `<text x="${n(x + s / 2)}" y="${n(y + s * .7)}" text-anchor="middle" font-family="system-ui,sans-serif" font-weight="800" font-size="${n(s * .58)}" fill="#fff">${esc(String(letter).slice(0, 1))}</text>`,
  };
  h.hand = (p) => `<circle cx="${n(p[0])}" cy="${n(p[1])}" r="6.5" fill="${PAPER}" stroke="${INK}" stroke-width="3.5"/>`;


  // ---------- skins: the crew shares Zro's rig, so every mood works for every bot ----------
  // Each skin swaps the eyewear (still obeys shades on/low/up/off), hair or headwear, neck piece,
  // chest emblem and body tint. All markup is constants and numbers.
  const SKINS = {
    zro: { name: 'Zro', accent: GOLD },
    neon: { name: 'Nyx', accent: '#62d6ff', body: '#e6f7ff',
      hairFront: (x, y) => `<path d="M${x - 17} ${n(y - 1)} Q${x - 19} ${n(y - 20)} ${x} ${n(y - 19)} Q${x + 18} ${n(y - 19)} ${x + 17} ${n(y - 2)} L${x + 12} ${n(y - 10)} L${x + 7} ${n(y - 5)} L${x + 2} ${n(y - 11)} L${x - 4} ${n(y - 6)} L${x - 9} ${n(y - 12)} L${x - 13} ${n(y - 5)} Z" fill="${INK}" stroke="${INK}" stroke-width="2.5" stroke-linejoin="round"/>` +
        `<path d="M${x + 3} ${n(y - 17)} Q${x + 10} ${n(y - 16)} ${x + 13} ${n(y - 9)}" fill="none" stroke="#62d6ff" stroke-width="2.6" stroke-linecap="round"/>` +
        `<path d="M${x + 7} ${n(y - 18)} L${x + 10} ${n(y - 30)}" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>` +
        `<path d="M${x + 13} ${n(y - 45)} A8 8 0 1 0 ${x + 13} ${n(y - 29)} A3.5 8 0 1 1 ${x + 13} ${n(y - 45)} Z" fill="${GOLD}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>`,
      eyewear: (x, y, oy, glint) => `<rect x="${x - 16}" y="${n(y - 8 + oy)}" width="32" height="9.5" rx="4.75" fill="#62d6ff" stroke="${INK}" stroke-width="2.6"/>` +
        `<path d="M${x - 11} ${n(y - 5 + oy)} H${x + 2}" stroke="#fff" stroke-width="${glint ? 2.4 : 1.6}" stroke-linecap="round" opacity=".9"/>`,
      neck: (x, y) => `<path d="M${x - 13} ${n(y + 15)} Q${x} ${n(y + 25)} ${x + 13} ${n(y + 15)} M${x + 7} ${n(y + 20)} q3 8 9 14" fill="none" stroke="${INK}" stroke-width="9" stroke-linecap="round"/>` +
        `<path d="M${x - 13} ${n(y + 15)} Q${x} ${n(y + 25)} ${x + 13} ${n(y + 15)} M${x + 7} ${n(y + 20)} q3 8 9 14" fill="none" stroke="#62d6ff" stroke-width="4.5" stroke-linecap="round"/>`,
      emblem: (d) => h.star(99, 121 + d, 6.5, '#62d6ff') },
    claude: { name: 'Sol', accent: '#ff9a5a', body: '#fff0e4', seeThrough: true,
      hairBack: (x, y) => [-165, -140, -115, -90, -65, -40, -15].map((a) => { const r = Math.PI / 180, c = Math.cos(a * r), si = Math.sin(a * r), c1 = Math.cos((a - 12) * r), s1 = Math.sin((a - 12) * r), c2 = Math.cos((a + 12) * r), s2 = Math.sin((a + 12) * r);
        return `<path d="M${n(x + c1 * 15)} ${n(y + s1 * 15)} L${n(x + c * 30)} ${n(y + si * 30)} L${n(x + c2 * 15)} ${n(y + s2 * 15)} Z" fill="#ff9a5a" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>`; }).join(''),
      hairFront: (x, y) => `<path d="M${x - 15} ${n(y - 7)} Q${x - 6} ${n(y - 17)} ${x + 4} ${n(y - 12)} Q${x + 11} ${n(y - 18)} ${x + 16} ${n(y - 6)}" fill="none" stroke="${INK}" stroke-width="3.6" stroke-linecap="round"/>`,
      eyewear: (x, y, oy) => `<path d="M${x - 12} ${n(y - 3 + oy)} L${x - 18} ${n(y - 5 + oy)}" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>` +
        `<circle cx="${x - 6}" cy="${n(y - 3 + oy)}" r="6.3" fill="#fff" fill-opacity=".35" stroke="${INK}" stroke-width="2.6"/><circle cx="${x + 7}" cy="${n(y - 3 + oy)}" r="6.3" fill="#fff" fill-opacity=".35" stroke="${INK}" stroke-width="2.6"/>` +
        `<path d="M${x} ${n(y - 4 + oy)} Q${x + 0.5} ${n(y - 6 + oy)} ${x + 1} ${n(y - 4 + oy)}" fill="none" stroke="${INK}" stroke-width="2.4"/>`,
      neck: (x, y) => `<path d="M${x} ${n(y + 20)} L${x - 10} ${n(y + 14)} L${x - 10} ${n(y + 26)} Z M${x} ${n(y + 20)} L${x + 10} ${n(y + 14)} L${x + 10} ${n(y + 26)} Z" fill="#ff9a5a" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/><circle cx="${x}" cy="${n(y + 20)}" r="3" fill="${INK}"/>`,
      emblem: (d) => `<circle cx="99" cy="${n(121 + d)}" r="7.5" fill="#ff9a5a" stroke="${INK}" stroke-width="2.4"/><path d="M95 ${n(121 + d)} l3 3 l5 -6" fill="none" stroke="${INK}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>` },
    grok: { name: 'Vex', accent: '#c9c9d1', body: '#ececf2',
      hairFront: (x, y) => `<path d="M${x - 7} ${n(y - 14)} L${x - 11} ${n(y - 28)} L${x - 4} ${n(y - 21)} L${x - 1} ${n(y - 34)} L${x + 3} ${n(y - 21)} L${x + 10} ${n(y - 29)} L${x + 7} ${n(y - 14)} Z" fill="${INK}" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>` +
        `<path d="M${x - 1} ${n(y - 30)} L${x + 1} ${n(y - 22)}" stroke="#e5484d" stroke-width="2" stroke-linecap="round"/>`,
      eyewear: (x, y, oy, glint) => `<path d="M${x - 17} ${n(y - 9 + oy)} L${x + 17} ${n(y - 10 + oy)} L${x + 13} ${n(y + 1 + oy)} L${x + 3} ${n(y + 1 + oy)} L${x} ${n(y - 3 + oy)} L${x - 3} ${n(y + 1 + oy)} L${x - 13} ${n(y + 1 + oy)} Z" fill="${INK}" stroke="${INK}" stroke-width="2" stroke-linejoin="round"/>` +
        `<path d="M${x - 12} ${n(y - 6 + oy)} l7 -.3 M${x + 5} ${n(y - 6.6 + oy)} l7 -.3" stroke="#e5484d" stroke-width="${glint ? 2.4 : 1.8}" stroke-linecap="round"/>`,
      neck: (x, y) => `<path d="M${x - 13} ${n(y + 15)} Q${x} ${n(y + 25)} ${x + 13} ${n(y + 15)}" fill="none" stroke="${INK}" stroke-width="7" stroke-linecap="round"/>` +
        [-8, 0, 8].map((o) => `<path d="M${x + o - 3} ${n(y + 20 + Math.abs(o) * -.35)} L${x + o} ${n(y + 27 + Math.abs(o) * -.35)} L${x + o + 3} ${n(y + 20 + Math.abs(o) * -.35)} Z" fill="#c9c9d1" stroke="${INK}" stroke-width="1.8" stroke-linejoin="round"/>`).join(''),
      emblem: (d) => `<path d="M101 ${n(110 + d)} L93 ${n(123 + d)} L99 ${n(123 + d)} L96 ${n(133 + d)} L106 ${n(118 + d)} L100 ${n(118 + d)} L103 ${n(110 + d)} Z" fill="#e5484d" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` },
    gpt: { name: 'Ace', accent: '#57e3a0', body: '#e3f9ee',
      hairFront: (x, y) => `<path d="M${x - 15} ${n(y - 8)} Q${x - 27} ${n(y - 10)} ${x - 30} ${n(y - 4)} Q${x - 23} ${n(y - 1)} ${x - 14} ${n(y - 4)} Z" fill="#2c9c6a" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>` +
        `<path d="M${x - 17} ${n(y - 5)} Q${x - 17} ${n(y - 23)} ${x} ${n(y - 23)} Q${x + 17} ${n(y - 23)} ${x + 17} ${n(y - 5)} Q${x} ${n(y - 9)} ${x - 17} ${n(y - 5)} Z" fill="#57e3a0" stroke="${INK}" stroke-width="2.8" stroke-linejoin="round"/>` +
        `<path d="M${x} ${n(y - 23)} Q${x - 2} ${n(y - 15)} ${x - 1} ${n(y - 8)}" fill="none" stroke="${INK}" stroke-width="1.8"/><circle cx="${x}" cy="${n(y - 23)}" r="2.6" fill="${INK}"/>` +
        `<rect x="${x + 9}" y="${n(y - 29)}" width="10" height="14" rx="2" fill="#fff" stroke="${INK}" stroke-width="2" transform="rotate(18 ${x + 14} ${n(y - 22)})"/>` +
        `<path d="M${x + 14} ${n(y - 26)} c-3 3 -3 5 0 5 c3 0 3 -2 0 -5 Z M${x + 14} ${n(y - 22)} l-1.5 3 h3 Z" fill="${INK}" transform="rotate(18 ${x + 14} ${n(y - 22)})"/>`,
      eyewear: (x, y, oy, glint) => `<path d="M${x - 18} ${n(y - 6 + oy)} L${x - 14} ${n(y - 6 + oy)} M${x - 2} ${n(y - 6.5 + oy)} H${x + 2}" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>` +
        [-1, 1].map((sd) => { const cx = x + sd * 7.5 + 0.5; return `<path d="M${n(cx - 6)} ${n(y - 7 + oy)} H${n(cx + 6)} Q${n(cx + 6.5)} ${n(y + 2 + oy)} ${n(cx)} ${n(y + 3 + oy)} Q${n(cx - 6.5)} ${n(y + 2 + oy)} ${n(cx - 6)} ${n(y - 7 + oy)} Z" fill="#1f6f4a" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>`; }).join('') +
        `<path d="M${x - 10} ${n(y - 4 + oy)} l3 -1.2 M${x + 5} ${n(y - 4 + oy)} l3 -1.2" stroke="#fff" stroke-width="${glint ? 2.2 : 1.5}" stroke-linecap="round"/>`,
      neck: (x, y) => `<path d="M${x - 15} ${n(y + 14)} Q${x} ${n(y + 30)} ${x + 15} ${n(y + 14)}" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>` +
        `<rect x="${x - 21}" y="${n(y + 9)}" width="9" height="13" rx="4" fill="#57e3a0" stroke="${INK}" stroke-width="2.4"/><rect x="${x + 12}" y="${n(y + 9)}" width="9" height="13" rx="4" fill="#57e3a0" stroke="${INK}" stroke-width="2.4"/>`,
      emblem: (d) => `<path d="M99 ${n(112 + d)} C95 ${n(117 + d)} 91 ${n(119 + d)} 92 ${n(123 + d)} C93 ${n(127 + d)} 97 ${n(126 + d)} 98 ${n(124 + d)} L96 ${n(130 + d)} H102 L100 ${n(124 + d)} C101 ${n(126 + d)} 105 ${n(127 + d)} 106 ${n(123 + d)} C107 ${n(119 + d)} 103 ${n(117 + d)} 99 ${n(112 + d)} Z" fill="${INK}"/>` },
  };

  const limb = (a) => `M${n(a[0][0])} ${n(a[0][1])} Q${n(a[1][0])} ${n(a[1][1])} ${n(a[2][0])} ${n(a[2][1])}`;
  const shift = (a, d) => a.map(([x, y]) => [x, y + d]);

  // ---------- the figure ----------
  // Pose fields (all optional):
  //  dy: torso/arms/head bob (feet stay planted) · lift: whole body up (jumps; feet too) · dx: whole body x
  //  rot: whole-body rotation (deg, around the feet) · sx, sy: squash/stretch around the feet
  //  hx, hy: head centre (default 99, 76) · tilt: head rotation (deg)
  //  L, R: arms [[shoulder],[elbow-ish control],[hand]] in stage coords (before dy)
  //  F: feet [[lx,ly],[rx,ry]] (default [[84,180],[114,180]]) · K: knee controls [[lx,ly],[rx,ry]]
  //  shades: 'on' | 'up' (on forehead) | 'low' (peeking over) | 'off' · eyes (when visible): 'open'|'closed'|'happy'|'wide'|'x'|'wink'|'hearts'|'stars'
  //  brows: 'up'|'angry'|'sad' · mouth: number (oval height) · mouthW, mouthX · mouthShape: 'o'|'smile'|'grin'|'frown'|'flat'|'tongue'|'wavy'
  //  blush: true · glint: true · chain: false hides the chain · noShadow: true
  //  back (behind body), mid (between torso and arms), top (front-most, not transformed by lift/rot), over (front, moves with body)
  function figure(p) {
    const S = SKINS[p.skin] || SKINS.zro;
    const d = p.dy || 0, hx = p.hx ?? 99, hy = (p.hy ?? 76) + d, t = p.tilt || 0;
    const L = shift(p.L || [[78, 102], [66, 124], [66, 146]], d);
    const R = shift(p.R || [[120, 102], [132, 124], [132, 146]], d);
    const F = p.F || [[84, 180], [114, 180]];
    const K = p.K || [[(86 + F[0][0]) / 2, (144 + d + F[0][1]) / 2], [(112 + F[1][0]) / 2, (144 + d + F[1][1]) / 2]];
    const mx = hx + (p.mouthX ?? 5), my = hy + 8, mw = p.mouthW ?? 5, mh = p.mouth ?? 3;
    const shades = p.shades || 'on', eyes = p.eyes || 'open';
    const lift = p.lift || 0, dx = p.dx || 0;
    const tf = `translate(${n(dx)} ${n(-lift)}) rotate(${n(p.rot || 0)} 99 184) translate(99 184) scale(${n(p.sx ?? 1)} ${n(p.sy ?? 1)}) translate(-99 -184)`;

    let mouth;
    switch (p.mouthShape || 'o') {
      case 'smile': mouth = h.path(`M${n(mx - mw)} ${n(my - 1)} Q${n(mx)} ${n(my + mh + 3)} ${n(mx + mw)} ${n(my - 1)}`, { w: 3 }); break;
      case 'grin': mouth = `<path d="M${n(mx - mw - 1)} ${n(my - 2)} Q${n(mx)} ${n(my + mh + 6)} ${n(mx + mw + 1)} ${n(my - 2)} Z" fill="${INK}"/>`; break;
      case 'frown': mouth = h.path(`M${n(mx - mw)} ${n(my + 3)} Q${n(mx)} ${n(my - 3)} ${n(mx + mw)} ${n(my + 3)}`, { w: 3 }); break;
      case 'flat': mouth = h.path(`M${n(mx - mw)} ${n(my + 1)} H${n(mx + mw)}`, { w: 3 }); break;
      case 'wavy': mouth = h.path(`M${n(mx - mw)} ${n(my + 1)} q2 -3 ${n(mw / 2)} 0 t${n(mw / 2)} 0 t${n(mw / 2)} 0 t${n(mw / 2)} 0`, { w: 2.6 }); break;
      case 'tongue': mouth = `<path d="M${n(mx - mw - 1)} ${n(my - 2)} Q${n(mx)} ${n(my + mh + 6)} ${n(mx + mw + 1)} ${n(my - 2)} Z" fill="${INK}"/><ellipse cx="${n(mx + 1)}" cy="${n(my + mh + 2)}" rx="3.2" ry="3.6" fill="#ff7a9c" stroke="${INK}" stroke-width="1.6"/>`; break;
      default: mouth = `<ellipse cx="${n(mx)}" cy="${n(my)}" rx="${n(mw)}" ry="${n(mh)}" fill="${INK}"/>`;
    }
    const eyeAt = (ex, ey, kind) => {
      switch (kind) {
        case 'closed': return h.path(`M${n(ex - 3.5)} ${n(ey)} Q${n(ex)} ${n(ey + 2.5)} ${n(ex + 3.5)} ${n(ey)}`, { w: 2.6 });
        case 'happy': return h.path(`M${n(ex - 3.5)} ${n(ey + 1.5)} Q${n(ex)} ${n(ey - 3)} ${n(ex + 3.5)} ${n(ey + 1.5)}`, { w: 2.6 });
        case 'wide': return `<circle cx="${n(ex)}" cy="${n(ey)}" r="3.6" fill="#fff" stroke="${INK}" stroke-width="2"/><circle cx="${n(ex)}" cy="${n(ey)}" r="1.6" fill="${INK}"/>`;
        case 'x': return h.path(`M${n(ex - 3)} ${n(ey - 3)} l6 6 M${n(ex + 3)} ${n(ey - 3)} l-6 6`, { w: 2.4 });
        case 'hearts': return h.heart(ex, ey - 4, .45);
        case 'stars': return h.star(ex, ey, 4.2);
        default: return `<circle cx="${n(ex)}" cy="${n(ey)}" r="2.2" fill="${INK}"/>`;
      }
    };
    const eyesSvg = () => eyeAt(hx - 6, hy - 3, eyes === 'wink' ? 'open' : eyes) + eyeAt(hx + 7, hy - 3, eyes === 'wink' ? 'closed' : eyes);
    const lens = (oy) => `<path d="M${hx - 14} ${n(hy - 3 + oy)} L${hx - 19} ${n(hy - 4 + oy)}" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>` +
      `<rect x="${hx - 14}" y="${n(hy - 7 + oy)}" width="12" height="8.5" rx="3.2" fill="${INK}"/><rect x="${hx + 2}" y="${n(hy - 7 + oy)}" width="12" height="8.5" rx="3.2" fill="${INK}"/>` +
      `<path d="M${hx - 2} ${n(hy - 4 + oy)} Q${hx} ${n(hy - 6 + oy)} ${hx + 2} ${n(hy - 4 + oy)}" fill="none" stroke="${INK}" stroke-width="2.5"/>` +
      (p.glint ? `<path d="M${hx - 11} ${n(hy - 4.5 + oy)} l3.5 -1.6 M${hx + 5} ${n(hy - 4.5 + oy)} l3.5 -1.6" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>` : '');
    let face = '';
    const wear = (oy) => (S.eyewear ? S.eyewear(hx, hy, oy, p.glint) : lens(oy));
    if (shades === 'on') face = (S.seeThrough ? eyesSvg() : '') + wear(0);
    else if (shades === 'low') face = eyesSvg() + wear(4.5);
    else if (shades === 'up') face = eyesSvg() + wear(-10);
    else face = eyesSvg();
    const brow = { up: [-3, -2], angry: [3, -3], sad: [-3, 3] }[p.brows];
    if (brow) { const by = hy - (shades === 'on' ? 10 : 8); face += h.path(`M${hx - 11} ${n(by + brow[1] / 2)} L${hx - 3} ${n(by - brow[1] / 2 + brow[0] / 2)} M${hx + 3} ${n(by - brow[1] / 2 + brow[0] / 2)} L${hx + 11} ${n(by + brow[1] / 2)}`, { w: 2.6 }); }
    if (p.blush) face += `<ellipse cx="${hx - 9}" cy="${n(hy + 5)}" rx="3.5" ry="2" fill="#ff8fab" opacity=".8"/><ellipse cx="${hx + 11}" cy="${n(hy + 5)}" rx="3.5" ry="2" fill="#ff8fab" opacity=".8"/>`;

    const chain = p.chain === false ? '' : S.neck ? S.neck(hx, hy) :
      `<path d="M${hx - 13} ${n(hy + 15)} Q${hx} ${n(hy + 27)} ${hx + 13} ${n(hy + 15)}" fill="none" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>` +
      `<path d="M${hx - 13} ${n(hy + 15)} Q${hx} ${n(hy + 27)} ${hx + 13} ${n(hy + 15)}" fill="none" stroke="${GOLD}" stroke-width="2.6" stroke-dasharray="4 2.5" stroke-linecap="round"/>` +
      `<rect x="${hx - 4}" y="${n(hy + 19)}" width="8" height="8" rx="2" fill="${GOLD}" stroke="${INK}" stroke-width="2"/>`;
    const sh = p.noShadow ? '' : `<ellipse cx="${n(99 + dx)}" cy="189" rx="${n(Math.max(14, 34 - lift * .35))}" ry="${n(Math.max(2, 4 - lift * .04))}" fill="${INK}" opacity="${n(Math.max(.06, .16 - lift * .003))}"/>`;
    const shoe = (f, side) => `<ellipse cx="${n(f[0] + side * 3)}" cy="${n(f[1] + 4)}" rx="12" ry="5" fill="${INK}"/>`;

    return `${sh}<g transform="${tf}">
      ${p.back || ''}
      ${h.tube(`M86 ${n(144 + d)} Q${n(K[0][0])} ${n(K[0][1])} ${n(F[0][0])} ${n(F[0][1])}`, 13)}${h.tube(`M112 ${n(144 + d)} Q${n(K[1][0])} ${n(K[1][1])} ${n(F[1][0])} ${n(F[1][1])}`, 13)}
      ${shoe(F[0], -1)}${shoe(F[1], 1)}
      <path d="M74 ${n(98 + d)} Q99 ${n(92 + d)} 124 ${n(98 + d)} L121 ${n(145 + d)} Q99 ${n(148 + d)} 77 ${n(145 + d)} Z" fill="${S.body || PAPER}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>
      <path d="M78 ${n(136 + d)} Q99 ${n(139 + d)} 120 ${n(136 + d)}" fill="none" stroke="${INK}" stroke-width="3.5" stroke-linecap="round"/>
      ${S.emblem ? S.emblem(d) : ''}${p.mid || ''}
      ${h.tube(limb(L), 9)}${h.tube(limb(R), 9)}${h.hand(L[2])}${h.hand(R[2])}
      ${chain}
      <g transform="rotate(${n(t)} ${n(hx)} ${n(hy)})">
        ${S.hairBack ? S.hairBack(hx, hy) : ''}<circle cx="${n(hx)}" cy="${n(hy)}" r="17" fill="${PAPER}" stroke="${INK}" stroke-width="4"/>
        ${S.hairFront ? '' : `<path d="M${n(hx - 15)} ${n(hy - 7)} Q${n(hx - 19)} ${n(hy + 2)} ${n(hx - 13)} ${n(hy + 9)}" fill="none" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`}
        ${mouth}${S.hairFront && shades !== 'up' ? S.hairFront(hx, hy) : ''}${face}${S.hairFront && shades === 'up' ? S.hairFront(hx, hy) : ''}${p.head || ''}
      </g>
      ${p.over || ''}
    </g>${p.top || ''}`;
  }

  // ---------- registry ----------
  const STATES = {};
  // define(name, { fps, frames: (opts) => [pose, ...], label, cat, still })  · still = frame index for reduced motion
  function define(name, spec) {
    if (!/^[a-z0-9-]+$/.test(name)) throw new Error(`bad animation name ${name}`);
    if (STATES[name]) throw new Error(`duplicate animation ${name}`);
    STATES[name] = { fps: 8, label: name, cat: 'misc', still: 0, ...spec };
  }

  // ---------- players: each owns its sprites and its own clock ----------
  function player(skin = 'zro') {
    const sprites = [], listeners = new Set();
    let state = 'rest', opts = {}, frames = null, fi = 0, timer = 0, loopsLeft = Infinity, then = null, frozen = false;
    const ensure = () => { if (!frames) frames = STATES[state].frames(opts); };
    function paint(s, f) { s.g.innerHTML = figure(skin === 'zro' ? f : { ...f, skin }); s.turb.setAttribute('seed', String(reduce.matches ? 1 : (fi % 3) + 1)); }
    function sprite(view = '0 0 200 200', label = 'Zro') {
      ensure();
      const id = ++uid, svg = document.createElementNS(NS, 'svg');
      svg.setAttribute('viewBox', view); svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', label);
      svg.innerHTML = `<defs><filter id="boil${id}" x="-5%" y="-5%" width="110%" height="110%">
        <feTurbulence type="fractalNoise" baseFrequency=".04" numOctaves="2" seed="1"/>
        <feDisplacementMap in="SourceGraphic" scale="2.4" xChannelSelector="R" yChannelSelector="G"/></filter></defs>
        <g class="fig" filter="url(#boil${id})"></g>`;
      const s = { svg, g: svg.querySelector('.fig'), turb: svg.querySelector('feTurbulence') };
      sprites.push(s); paint(s, frames[fi % frames.length]); return svg;
    }
    function tick() {
      const f = frames[fi % frames.length];
      for (const s of sprites) paint(s, f);
      fi++;
      if (fi % frames.length === 0 && --loopsLeft <= 0 && then) { const next = then; then = null; play(next.state, next); return; }
      schedule();
    }
    function schedule() {
      clearTimeout(timer);
      if (frozen || document.hidden || reduce.matches || !sprites.length) return;
      timer = setTimeout(tick, 1000 / STATES[state].fps);
    }
    function play(name, o = {}) {
      frozen = false; state = STATES[name] ? name : 'rest'; opts = o; frames = STATES[state].frames(o); fi = 0;
      loopsLeft = o.loops ?? Infinity; then = o.then || null;
      listeners.forEach((fn) => fn(state, o));
      if (reduce.matches) {
        for (const s of sprites) paint(s, frames[Math.min(STATES[state].still, frames.length - 1)]);
        if (then) { const next = then; then = null; setTimeout(() => play(next.state, next), 1200); }
        return;
      }
      tick();
    }
    function still(name, i, o = {}) { clearTimeout(timer); frozen = true; state = name; frames = STATES[name].frames(o); fi = i; for (const s of sprites) paint(s, frames[i % frames.length]); return { count: frames.length, fps: STATES[name].fps }; }
    function pause() { clearTimeout(timer); frozen = true; }
    function resume() { if (frozen) { frozen = false; schedule(); } }
    document.addEventListener('visibilitychange', () => { if (!document.hidden) schedule(); else clearTimeout(timer); });
    reduce.addEventListener?.('change', () => play(state, opts));
    function setSkin(k) { skin = SKINS[k] ? k : 'zro'; if (frames) for (const s of sprites) paint(s, frames[Math.max(0, fi - 1) % frames.length]); }
    return { sprite, play, still, pause, resume, setSkin, get skin() { return skin; }, get state() { return state; }, onChange: (fn) => listeners.add(fn) };
  }

  const main = player();
  return {
    define, player, figure, h, states: STATES, skins: SKINS,
    sprite: main.sprite, play: main.play, still: main.still, onChange: main.onChange,
    get state() { return main.state; },
    list: () => Object.entries(STATES).map(([name, s]) => ({ name, label: s.label, cat: s.cat, fps: s.fps })),
  };
})();
