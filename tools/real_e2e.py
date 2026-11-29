#!/usr/bin/env python3
"""Real-CLI end-to-end: map a fixture repo with the cartographer, then a Delegate review of it with a mid-job interrupt."""
import json, re, sys, threading, time, urllib.request
from pathlib import Path

B = "http://127.0.0.1:18790"
F = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/zro-fixtures")
T = re.search(r'zro-token" content="([^"]+)', urllib.request.urlopen(B + "/").read().decode()).group(1)


def req(path, body=None):
    r = urllib.request.Request(B + path, data=json.dumps(body).encode() if body is not None else None,
                               headers={"X-Zro-Token": T, "Content-Type": "application/json"}, method="POST" if body is not None else "GET")
    return urllib.request.urlopen(r, timeout=900)


def sse(path, body, tag, t0):
    out = []
    for raw in req(path, body):
        l = raw.decode()
        if l.startswith("data: "):
            e = json.loads(l[6:]); out.append(e)
            txt = e.get("label") or e.get("text") or e.get("rel") or e.get("brief") or ""
            if e["type"] == "map":
                txt = f"{e['map']['tree']['progress']}% by {e['map']['mapper']}"
            print(f"  {time.time() - t0:6.1f}s [{tag}] {e['type']:<12} {e.get('agent') or e.get('from', '')} {e.get('verdict', '')} {str(txt)[:150]!r}", flush=True)
    return out


t0 = time.time()
req("/api/vault", {"vault": str(F / "vault"), "autosave": True, "context": True})
ev = sse("/api/map", {"path": str(F / "shopapp")}, "map", t0)
m = next(e["map"] for e in ev if e["type"] == "map")
print("AREAS:", [(a["id"], a["status"], a["progress"], a.get("by"), a.get("note", "")[:70]) for a in m["tree"]["children"]])
print("SRC:", [(a["id"], a["status"], a["progress"], a.get("by"), a.get("note", "")[:70]) for a in m["tree"]["children"][0]["children"]])
print("SUMMARY:", m["summary"], "| NEXT:", m["next"])

t0 = time.time(); res = {}
th = threading.Thread(target=lambda: res.update(job=sse("/api/run", {"agent": "zro", "mode": "delegate",
        "text": f"Review the payments code in {F}/shopapp and list what must be fixed before launch. Keep it short."}, "job", t0)))
th.start(); time.sleep(25)
sub = sse("/api/interrupt", {"agent": "grok", "text": "Have a sub-agent list the 3 worst risks in a Stripe refund + webhook flow that has no signature check or idempotency."}, "sub", t0)
th.join()
final = next((e for e in res["job"] if e["type"] == "message"), {})
print("FINAL:", final.get("text", "")[:900])
print("SUB folded:", [(e.get("folded"), e.get("late")) for e in sub if e["type"] == "sub_result"])
