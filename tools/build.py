#!/usr/bin/env python3
"""Build the single-file zro.html from zro.src.html + engine + mood packs (inlined, no external files)."""
import base64, pathlib, re
root = pathlib.Path(__file__).resolve().parent.parent
src = (root / 'zro.src.html').read_text()
parts = [root / 'zro-engine.js', root / 'zro-pack-core.js'] + [root / f'zro-pack-{p}.js' for p in 'abcd' if (root / f'zro-pack-{p}.js').exists()]
js = '\n'.join(p.read_text() for p in parts)
assert '</script' not in js.lower(), 'a pack contains </script>'
img = 'data:image/png;base64,' + base64.b64encode((root / 'ref/zro-line.png').read_bytes()).decode()
out = src.replace('__ZRO__', img).replace('/*__ZRO_ANIM__*/', js)
(root / 'zro.html').write_text(out)
moods = js.count('ZRO.define(') - 1 + 5  # core registers its 5 in one loop call
print(f"zro.html {len(out):,} bytes · packs: {', '.join(p.name for p in parts)} · moods: {moods}")
