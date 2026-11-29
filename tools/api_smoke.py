#!/usr/bin/env python3
"""API smoke test for maps, vault and interrupts against a running zro_server (use --fake + fixtures)."""
import json, re, sys, threading, time, urllib.request
from pathlib import Path

B = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:18791"
F = Path(sys.argv[2] if len(sys.argv) > 2 else "/tmp/zro-fixtures")
T = re.search(r'zro-token" content="([^"]+)', urllib.request.urlopen(B + "/").read().decode()).group(1)


def req(path, body=None):
    r = urllib.request.Request(B + path, data=json.dumps(body).encode() if body is not None else None,
                               headers={"X-Zro-Token": T, "Content-Type": "application/json"}, method="POST" if body is not None else "GET")
    try:
        return urllib.request.urlopen(r, timeout=600)
    except urllib.error.HTTPError as e:
        return e


def sse(path, body, tag):
    out = []
    for raw in req(path, body):
        l = raw.decode()
        if l.startswith("data: "):
            e = json.loads(l[6:]); out.append(e)
            short = {k: (str(v)[:90]) for k, v in e.items() if k not in ("map",)}
            print(f"  [{tag}] {short}")
    return out


print("vault set:", json.loads(req("/api/vault", {"vault": str(F / "vault")}).read())["vault"])
r = req("/api/vault", {"vault": "/"}); print("vault '/':", r.code, r.read()[:80])
r = req("/api/map", {"path": "/etc/../"}); print("map '/':", r.code, r.read()[:80])
ev = sse("/api/map", {"path": str(F / "shopapp")}, "map")
m = next(e["map"] for e in ev if e["type"] == "map")
t = m["tree"]
print("MAP", m["id"], t["progress"], t["status"], [(a["name"], a["status"], a["progress"]) for a in t["children"]])
print("  src kids:", [(c["name"], c["status"], c["progress"], c["todo"]) for c in t["children"][0]["children"]])
print("  vault:", m.get("vault"))
print("maps list:", [x["name"] for x in json.loads(req("/api/maps").read())["maps"]])
print("map get:", json.loads(req("/api/maps/" + m["id"]).read())["name"], "| bad id:", req("/api/maps/..%2Fx").code)

res = {}
th = threading.Thread(target=lambda: res.update(job=sse("/api/run", {"agent": "zro", "mode": "delegate", "text": f"Review the payments refunds code in {F}/shopapp"}, "job")))
th.start(); time.sleep(0.9)
sub = sse("/api/interrupt", {"agent": "grok", "text": "have a sub-agent check webhook signature handling"}, "sub")
th.join()
print("sub folded:", [e.get("folded") for e in sub if e["type"] == "sub_result"])
print("job types:", [e["type"] for e in res["job"]])
print("search:", [h["title"] for h in json.loads(req("/api/vault/search?q=stripe+refunds").read())["hits"]])
st = json.loads(req("/api/vault").read()); print("vault status: notes", st["notes"], "recent", [x["rel"] for x in st["recent"]][:6])
