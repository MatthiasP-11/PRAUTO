"""Test step 1: every Adheart ad since 1 June that links to one of the sheet rows' competitor shops."""
import sys, json, time, datetime as dt, concurrent.futures as cf
sys.path.insert(0, 'competitor_list')
import adheart as a

rows = json.load(open('data/adtest/rows.json'))
doms = sorted({r['Competitor domain'].strip().lower().replace('www.', '') for r in rows if r.get('Competitor domain')})
groups = [doms[i:i + 10] for i in range(0, len(doms), 10)]
edges = ["2026-06-01", "2026-07-01", "2026-08-01", "2026-09-01", "2026-10-01", "2026-11-01", "2026-12-04"]
jobs = [(g, lo, hi) for g in groups for lo, hi in zip(edges, edges[1:])]


def run(job):
    g, lo, hi = job
    part = " OR ".join(f'"*{d}*"' for d in g)
    q = f'funnel.link.uri = ({part}) startDate >= "{lo}" startDate < "{hi}"'
    ads, tok = [], None
    for _ in range(60):
        body = {"query": q, "orderBy": "startDate desc", "pageSize": 100}
        if tok: body["pageToken"] = tok
        try:
            r = a._post("/advertisements:search", body)
        except Exception as e:
            print("fail", lo, g[0], str(e)[:100], flush=True); break
        ads += r.get("advertisements", [])
        tok = r.get("nextPageToken")
        if not tok: break
    print(lo, g[0], len(ads), flush=True)
    return ads


t = time.time()
seen = {}
with cf.ThreadPoolExecutor(4) as ex:
    for ads in ex.map(run, jobs):
        for x in ads: seen[x["metaAdId"]] = x
json.dump(list(seen.values()), open('data/adtest/pool.json', 'w'))
print("done", len(seen), "ads", round(time.time() - t), "s")
