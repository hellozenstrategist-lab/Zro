// Usage: node tools/check.mjs zro-pack-a.js [more packs...]
// Loads the engine + core pack + the given packs in a stub DOM, then validates every animation they define.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const ctx = { console, Math, String, Number, Object, Array, JSON, setTimeout, clearTimeout,
  document: { hidden: true, addEventListener() {}, createElementNS() { throw new Error('no DOM in checker'); } },
  matchMedia: () => ({ matches: false, addEventListener() {} }) };
vm.createContext(ctx);
const load = (f) => vm.runInContext(fs.readFileSync(path.resolve(root, f), 'utf8') + '\n;globalThis.ZRO = ZRO;', ctx, { filename: f });
load('zro-engine.js');
const before = new Set(Object.keys(ctx.ZRO.states));
load('zro-pack-core.js');
const coreNames = new Set(Object.keys(ctx.ZRO.states));
const packs = process.argv.slice(2);
const owner = {};
for (const p of packs) {
  const pre = new Set(Object.keys(ctx.ZRO.states));
  try { load(p); } catch (e) { console.error(`FAIL ${p}: ${e.message}`); process.exit(1); }
  for (const k of Object.keys(ctx.ZRO.states)) if (!pre.has(k)) owner[k] = p;
}
let bad = 0, xml = [];
const names = Object.keys(owner);
for (const name of names) {
  const s = ctx.ZRO.states[name], errs = [];
  if (!s.label || s.label === name && !/^[A-Z]/.test(s.label)) errs.push('needs a human label');
  if (!s.cat || s.cat === 'misc') errs.push('needs a cat');
  if (!(s.fps >= 3 && s.fps <= 14)) errs.push(`fps ${s.fps} outside 3..14`);
  let frames;
  try { frames = s.frames({}); } catch (e) { errs.push('frames() threw: ' + e.message); }
  if (frames) {
    if (!Array.isArray(frames) || frames.length < 4 || frames.length > 24) errs.push(`frame count ${frames?.length} outside 4..24`);
    const outs = new Set();
    frames.forEach((f, i) => {
      let m; try { m = ctx.ZRO.figure(f); } catch (e) { errs.push(`frame ${i} threw ${e.message}`); return; }
      if (/NaN|undefined|null|\[object/.test(m)) errs.push(`frame ${i} contains NaN/undefined/null/[object`);
      outs.add(m); xml.push([name, i, m]);
    });
    if (outs.size < Math.min(3, frames.length)) errs.push(`only ${outs.size} distinct frames`);
    if (!(s.still >= 0 && s.still < frames.length)) errs.push('still index out of range');
  }
  if (errs.length) { bad++; console.log(`✗ ${name} (${owner[name]}): ${errs.join('; ')}`); }
}
// XML well-formedness via python
const tmp = path.join(root, 'tools', '.xmlcheck.json');
fs.writeFileSync(tmp, JSON.stringify(xml));
try {
  const out = execFileSync('python3', ['-c', `
import json,sys,xml.dom.minidom as m
bad=0
for name,i,s in json.load(open(sys.argv[1])):
    try: m.parseString('<svg xmlns="http://www.w3.org/2000/svg">'+s+'</svg>')
    except Exception as e:
        bad+=1; print(f"✗ {name} frame {i}: invalid SVG markup: {e}")
print(f"XMLBAD {bad}")`, tmp], { encoding: 'utf8' });
  const m = out.match(/XMLBAD (\d+)/); if (m && +m[1]) bad += +m[1];
  process.stdout.write(out.replace(/XMLBAD \d+\n?/, ''));
} finally { fs.rmSync(tmp, { force: true }); }
const cats = {};
for (const n of names) cats[ctx.ZRO.states[n].cat] = (cats[ctx.ZRO.states[n].cat] || 0) + 1;
console.log(`${names.length} animations checked from ${packs.join(', ') || '(none)'} · categories ${JSON.stringify(cats)} · ${bad ? bad + ' problem(s)' : 'all OK'}`);
process.exit(bad ? 1 : 0);
