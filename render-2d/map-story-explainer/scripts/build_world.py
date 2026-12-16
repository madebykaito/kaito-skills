"""build_world.py: turn a Natural Earth countries file into the renderer's map data (data/world.js).

    python build_world.py <ne_50m_admin_0_countries.geojson> [--out ../data/world.js] [--decimals 3]

The kit already ships data/world.js, made from Natural Earth's 1:50m countries (public domain).
You only need this script if you want a different Natural Earth file (for example the 1:10m one for close-ups).

What it writes:
- every country as polygons (outer ring + holes), with its 3-letter id (ADM0_A3), name and label point;
- the coastlines: every edge that belongs to only one country (land meets sea);
- the land borders: every edge two countries share, written once.
Edges on the 180th meridian and the south pole line are dropped, so no fake coast shows up there.
"""
import argparse
import json
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("geojson")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "data", "world.js"))
    ap.add_argument("--decimals", type=int, default=3)
    a = ap.parse_args()
    d = json.load(open(a.geojson, encoding="utf-8"))
    q = 10 ** a.decimals

    def rq(pt):
        return (int(round(pt[0] * q)), int(round(pt[1] * q)))

    countries = []
    for f in d["features"]:
        p = f["properties"]
        cid = p.get("ADM0_A3") or p.get("ISO_A3") or p.get("NAME")
        g = f["geometry"]
        if not g:
            continue
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        out = []
        for P in polys:
            rings = []
            for r in P:
                pts = []
                for pt in r:
                    t = rq(pt)
                    if not pts or pts[-1] != t:
                        pts.append(t)
                if len(pts) > 1 and pts[0] == pts[-1]:
                    pts.pop()
                if len(pts) >= 3:
                    rings.append(pts)
            if rings:
                out.append(rings)
        if out:
            countries.append({"id": cid, "name": p.get("NAME") or cid,
                              "lx": p.get("LABEL_X"), "ly": p.get("LABEL_Y"), "polys": out})

    def seg_key(a_, b_):
        return (a_, b_) if a_ <= b_ else (b_, a_)

    count = Counter()
    for c in countries:
        for P in c["polys"]:
            for r in P:
                n = len(r)
                for i in range(n):
                    count[seg_key(r[i], r[(i + 1) % n])] += 1

    def fake(a_, b_):
        lim = 180 * q
        if abs(a_[0]) >= lim - 1 and abs(b_[0]) >= lim - 1:
            return True
        if a_[1] <= -89 * q and b_[1] <= -89 * q:
            return True
        return False

    coast, borders, done = [], [], set()
    for c in countries:
        for P in c["polys"]:
            for r in P:
                n = len(r)
                runs = {"coast": [], "border": []}
                cur_kind, cur = None, []
                for i in range(n):
                    a_, b_ = r[i], r[(i + 1) % n]
                    k = seg_key(a_, b_)
                    if fake(a_, b_):
                        kind = None
                    elif count[k] == 1:
                        kind = "coast"
                    elif k in done:
                        kind = None
                    else:
                        kind = "border"
                        done.add(k)
                    if kind != cur_kind or (cur and cur[-1] != a_):
                        if cur_kind and len(cur) > 1:
                            runs[cur_kind].append(cur)
                        cur = [a_] if kind else []
                        cur_kind = kind
                    if kind:
                        if not cur:
                            cur = [a_]
                        cur.append(b_)
                if cur_kind and len(cur) > 1:
                    runs[cur_kind].append(cur)
                # join a run that wraps past the ring's start
                for kind in ("coast", "border"):
                    rl = runs[kind]
                    if len(rl) > 1 and rl[-1][-1] == rl[0][0]:
                        rl[0] = rl[-1] + rl[0][1:]
                        rl.pop()
                coast += runs["coast"]
                borders += runs["border"]

    def flat(pts):
        return [v / q for pt in pts for v in pt]

    data = {
        "source": "Natural Earth 1:50m admin 0 countries (public domain, naturalearthdata.com)",
        "countries": [{"id": c["id"], "name": c["name"], "lx": c["lx"], "ly": c["ly"],
                       "p": [[flat(r) for r in P] for P in c["polys"]]} for c in countries],
        "coast": [flat(r) for r in coast],
        "borders": [flat(r) for r in borders],
    }
    txt = json.dumps(data, separators=(",", ":"))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("// Map data for the map-story renderer. " + data["source"] + "\n")
        f.write("window.WORLD=" + txt + ";\n")
    nv = sum(len(r) for c in countries for P in c["polys"] for r in P)
    print("countries %d, vertices %d, coast lines %d, border lines %d, %.1f MB -> %s" % (
        len(countries), nv, len(coast), len(borders), len(txt) / 1e6, os.path.abspath(a.out)))


if __name__ == "__main__":
    main()
