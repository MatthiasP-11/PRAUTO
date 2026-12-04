"""Step 2b (fix 2, 4 Dec): UK reach, only for pages that run ads in the UK.

Step 2 asks Meta light questions without the per-country breakdown, so UK reach is missing (Meta's eu_total_reach
leaves the UK out). 17 of the 79 sheet rows had a UK-only Ad 1. Here:
  1. Adheart: which pages ran ads in GB since LOOKBACK days, linking to the step 1 shops or their other stores
     (10 shops per question; a question stops paging after 3 answer pages with no new page).
  2. Meta: only those pages, 10 per question, ads reached in GB, with the breakdown; reach = EU + UK.
Run after step 2 (both write the memory file; never at the same time).
    python3 fast_research/step2b_uk.py
"""
import concurrent.futures as cf, datetime as dt, json
from common import DATA, KEEP, LOOKBACK, TODAY, Step, load_memory, save_memory
import adheart as A
import meta_search as m

P = json.loads((DATA / "pages.json").read_text())
tiers, shops = P["tiers"], P["shops"]
from common import ROOT
notcomp = {l.strip().lower() for l in (ROOT / "ad_library_research" / "not_competitors.txt").read_text().split() if l.strip()}
# only shops that are in the competitor list themselves (4 Dec: the "other stores" chains also hold big brands)
doms = sorted(d for d in ({d for d in shops if shops[d]["tier"] in tiers} | {o for d in shops if shops[d]["tier"] in tiers for o in shops[d]["others"]})
              if d in shops and d not in notcomp)
since = (TODAY - dt.timedelta(days=LOOKBACK)).isoformat()


def uk_pages(group):
    q = ("funnel.link.uri = (" + " OR ".join(f'"*{d}/*" OR "*.{d}*" OR "*//{d}*"' for d in group) +
         f') placement.countries: "GB" startDate > "{since}"')
    found, tok, dry = set(), None, 0
    for _ in range(100):
        body = {"query": q, "orderBy": "startDate desc", "pageSize": 100}
        if tok: body["pageToken"] = tok
        try:
            r = A._post("/advertisements:search", body)
        except Exception as e:
            print("  uk search failed:", group[0], str(e)[:80], flush=True); break
        before = len(found)
        found |= {(x.get("page") or {}).get("metaPageId") for x in r.get("advertisements", [])} - {None}
        dry = 0 if len(found) > before else dry + 1
        tok = r.get("nextPageToken")
        if not tok or dry >= 3: break
    return found


with Step("step 2b UK reach") as s:
    pages = set()
    with cf.ThreadPoolExecutor(4) as ex:
        for f in ex.map(uk_pages, [doms[i:i + 10] for i in range(0, len(doms), 10)]): pages |= f
    pages = sorted(pages)
    s.note(f"Adheart: {len(pages)} pages with UK ads")
    mem, added, raised = load_memory(), 0, 0
    fields = m.FIELDS                                   # includes the per-country breakdown
    for i in range(0, len(pages), 10):
        params = {"search_page_ids": json.dumps(pages[i:i + 10]), "ad_reached_countries": '["GB"]', "ad_active_status": "ALL",
                  "ad_delivery_date_min": since, "fields": fields, "limit": 200}
        for _ in range(200):
            while True:
                try:
                    d = m.call(params); break
                except m.TooMuchData:
                    if params["limit"] <= 10: d = {}; break
                    params["limit"] //= 2
            for a in d.get("data", []):
                r = m.total_reach(a)
                old = mem["ads"].get(a["id"])
                if r < KEEP or (old and old["reach"] >= r): continue
                if old: old["reach"] = r; old["uk"] = True; raised += 1; continue
                mem["ads"][a["id"]] = {"page": a.get("page_id"), "page_name": a.get("page_name"), "reach": r, "uk": True,
                                       "start": a["ad_delivery_start_time"][:10], "stop": (a.get("ad_delivery_stop_time") or "")[:10],
                                       "body": ((a.get("ad_creative_bodies") or [""])[0] or "")[:400],
                                       "title": ((a.get("ad_creative_link_titles") or [""])[0] or "")[:150],
                                       "caption": ((a.get("ad_creative_link_captions") or [""])[0] or "")[:100],
                                       "lang": a.get("languages") or [], "seen": TODAY.isoformat()}
                added += 1
            nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
            if not nxt or not (d.get("paging") or {}).get("next"): break
            params["after"] = nxt
        save_memory(mem)
        if i % 100 == 0: print(f"  {i + 10}/{len(pages)} pages, {added} new ads, {raised} raised, usage max {m.stats['max_usage_pct']}%", flush=True)
    s.note(f"{added} ads new through UK reach, {raised} ads with higher reach (EU + UK)")
