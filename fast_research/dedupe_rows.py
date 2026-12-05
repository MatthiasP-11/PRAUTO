"""Picture duplicate check for written Flow E rows (owner, 5 Dec: rows 81-89 had the same image several times).
Step 4 only joined ads with the same Adheart creative group, which misses the same picture uploaded again. Here every
image ad gets a picture fingerprint (ad_library_research/creatives.py, PLAN.md rule 13): Ad 1 stays, then the
competitor's other ads for the same product, highest reach first, at most one per picture; videos are kept (the owner
checks them). Dry run by default; --write sends the new ads (alr_set_ads) for the rows given.
    python3 fast_research/dedupe_rows.py --run-id E-2026-12-05-1 [--rows 82,83] [--write]
"""
import json, re, sys
from urllib.parse import urlparse, unquote
from common import DATA, ROOT, load_memory
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
import creatives as C
from rx import rx

a = sys.argv[1:]
run_id = a[a.index("--run-id") + 1]
mem = load_memory()["ads"]
rows = json.loads((DATA / f"rows_{run_id}.json").read_text())
used = set(json.loads((DATA / "used_ads_raw.json").read_text())["fb"])
for c in json.loads((ROOT / "data" / "catalogue.json").read_text()): used |= set(c.get("used_fb_ids") or [])
sheet = rx({"action": "alr_rows"})["rows"]
key_row = {r["Row key"]: r["_row"] for r in sheet}
for r in sheet:
    if r.get("Run ID") == run_id: continue                 # this run's own ads are not "used"
    for v in r.values(): used |= set(re.findall(r"(?:id=|/s_)(\d{8,})", str(v)))
want = {int(x) for x in a[a.index("--rows") + 1].split(",")} if "--rows" in a else None


def host(u):
    h = urlparse(u or "").netloc.lower(); return h[4:] if h.startswith("www.") else h


LOC = {"uk", "de", "fr", "nl", "se", "dk", "fi", "be", "at", "ch", "ie", "en", "no", "it", "es", "pl", "nlbe", "ww"}


def path_key(u):
    parts = [p for p in re.sub(r"[^a-z0-9/-]", "", unquote(urlparse(u or "").path.lower())).split("/") if p and p not in LOC]
    return parts[0] if parts else ""


out = []
for r in rows:
    n = key_row.get(r["Row key"])
    if want and n not in want: continue
    ids = [re.search(r"s_(\d+)", x["link"]).group(1) for x in r["ads"]]
    ad1 = ids[0]
    shop, keys = r["Competitor domain"], {path_key(mem[i].get("link")) for i in ids}
    colls = {mem[i].get("collation") for i in ids} - {None}
    pool = [i for i, x in mem.items() if x["reach"] >= 12000 and x.get("link") and i not in used and i != ad1
            and shop in host(x["link"]) and (path_key(x["link"]) in keys or x.get("collation") in colls)
            and not ("VIDEO" in (x.get("media") or []) and "de" not in (x.get("lang") or []) and (x.get("video_s") or 0) > 150)]
    pool.sort(key=lambda i: -mem[i]["reach"])
    cand = [{"ad_id": i, "creative_preview": mem[i].get("preview"),
             "format": "VIDEO" if "VIDEO" in (mem[i].get("media") or []) else "IMAGE"} for i in [ad1] + pool]
    fp = C.fingerprints(cand, meta=False)
    kept, dropped = C.dedupe(cand, fp)
    kept = kept[:6]
    no_pic = [k["ad_id"] for k in kept if k["format"] == "IMAGE" and fp.get(k["ad_id"]) is None]
    old_dupes = len(ids) - len(C.dedupe([c for c in cand if c["ad_id"] in ids], fp)[0])
    print(f"row {n} {r['Product name'][:40]}: {len(ids)} ads, {old_dupes} picture duplicates; pool {len(pool)}, "
          f"after the check {len(kept)} different ads{' (UNDER 5)' if len(kept) < 5 else ''}"
          f"{', no picture for ' + ','.join(no_pic) if no_pic else ''}")
    out.append({"row": n, "Row key": r["Row key"], "kept": kept, "fp": fp})
    for k in kept: print(f"    {k['ad_id']} {k['format']:5} {mem[k['ad_id']]['reach']:>9,}")
if "--write" in a:
    from datetime import date
    from common import TODAY
    items = []
    for o in out:
        if len(o["kept"]) < 5: continue
        ads = []
        for k in o["kept"]:
            m = mem[k["ad_id"]]; end = date.fromisoformat(m["stop"]) if m["stop"] else TODAY
            ads.append({"link": f"https://adheart.me/en/ads/s_{k['ad_id']}", "reach": m["reach"],
                        "active_since": (end - date.fromisoformat(m["start"])).days + 1, "started_on": m["start"]})
        items.append({"Row key": o["Row key"], "ads": ads})
    print(rx({"action": "alr_set_ads", "rows": items}))
