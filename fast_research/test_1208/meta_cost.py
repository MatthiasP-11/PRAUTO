"""Test 8 Dec: what do the page filter and a 5-day cut save on Meta's limit, and what do they lose?

Takes 20 pages the filter keeps and 20 it drops (random, fixed seed), asks Meta for every ad of each page
(the same light question as step 2, one page per question so the cost of each page is known), and records per page:
ads Meta sent, questions, seconds Meta took to answer (Meta's limit counts mostly answer time), ads >= 12k.
Then Adheart is asked for the >= 12k ads (link, days running), to see which of them go to listed shops
(only those can become rows) and how many ran under 5 days.
Writes data/fast/test_1208.json; analyse.py prints the result. Uses its own memory file: the real memory is untouched.
    python3 fast_research/test_1208/meta_cost.py
"""
import datetime as dt, json, random, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import DATA, LOOKBACK, TODAY
import meta_search as m
import adheart as A

pf = json.loads((DATA / "page_filter.json").read_text())
P = json.loads((DATA / "pages.json").read_text())["pages"]
pages = [p for p in P if p in pf and pf[p]["with_link"] > 0]
rnd = random.Random(8)
keep = rnd.sample([p for p in pages if pf[p]["keep"]], 20)
drop = rnd.sample([p for p in pages if not pf[p]["keep"]], 20)
since = (TODAY - dt.timedelta(days=LOOKBACK)).isoformat()
FIELDS = "id,page_id,page_name,ad_delivery_start_time,ad_delivery_stop_time,eu_total_reach,ad_creative_link_captions"
out = {"keep": keep, "drop": drop, "pages": {}, "big": {}}
t0 = time.time()
for n, p in enumerate(keep + drop, 1):
    params = {"search_page_ids": json.dumps([p]), "ad_reached_countries": json.dumps(m.COUNTRIES.split(",")),
              "ad_active_status": "ALL", "ad_delivery_date_min": since, "fields": FIELDS, "limit": 1000}
    q = ads = secs = 0
    for _ in range(300):
        while True:
            try:
                t = time.time(); d = m.call(params); secs += time.time() - t; q += 1; break
            except m.TooMuchData:
                params["limit"] = max(10, params["limit"] // 2)
        for a in d.get("data", []):
            ads += 1
            r = a.get("eu_total_reach") or 0
            if r >= 12000:
                out["big"][a["id"]] = {"page": p, "reach": r, "start": a["ad_delivery_start_time"][:10],
                                       "stop": (a.get("ad_delivery_stop_time") or "")[:10]}
        nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
        if not nxt or not (d.get("paging") or {}).get("next"): break
        params["after"] = nxt
    out["pages"][p] = {"group": "keep" if p in keep else "drop", "ads": ads, "questions": q, "seconds": round(secs, 1),
                       "title": pf[p].get("title")}
    print(f"{n}/40 {p} {out['pages'][p]} usage max {m.stats['max_usage_pct']}% {round(time.time() - t0)}s", flush=True)
    (DATA / "test_1208.json").write_text(json.dumps(out))

# links and days running of the >= 12k ads, from Adheart (100 IDs per question)
ids = list(out["big"])
SINCE = (TODAY - dt.timedelta(days=LOOKBACK + 400)).isoformat()
for i in range(0, len(ids), 100):
    q = "metaAdId = (" + " OR ".join(f'"{x}"' for x in ids[i:i + 100]) + f') startDate > "{SINCE}"'
    tok = None
    for _ in range(5):
        body = {"query": q, "pageSize": 100}
        if tok: body["pageToken"] = tok
        r = A._post("/advertisements:search", body)
        for x in r.get("advertisements", []):
            b = out["big"].get(x["metaAdId"])
            if b is not None:
                b["link"] = ((x.get("funnel") or {}).get("link") or {}).get("uri", "")
                b["days"] = (x.get("activity") or {}).get("activeDays")
        tok = r.get("nextPageToken")
        if not tok: break
out["meta_stats"] = m.stats
(DATA / "test_1208.json").write_text(json.dumps(out))
print("done", m.stats, round(time.time() - t0), "s")
