"""Step 2: reach of every ad of the step 1 pages, from the Meta Ad Library, 10 pages per question.

First time for a page: all ads of the last LOOKBACK days. Next times: running ads again (their reach grows) and
stopped ads only since the last ask minus a week. Ads under KEEP reach are not kept. Memory saved after every
batch, so a stopped run goes on where it stopped (pages asked today are skipped).
    python3 fast_research/step2_reach.py [--max-pages N]
"""
import datetime as dt, json, sys
from common import DATA, KEEP, LOOKBACK, TODAY, Step, load_memory, save_memory
import meta_search as m

pages = json.loads((DATA / "pages.json").read_text())["pages"]
mem = load_memory()
todo = [p for p in pages if mem["pages"].get(p, {}).get("asked") != TODAY.isoformat()]
if "--max-pages" in sys.argv:
    todo = todo[:int(sys.argv[sys.argv.index("--max-pages") + 1])]
since0 = (TODAY - dt.timedelta(days=LOOKBACK)).isoformat()
countries = json.dumps(m.COUNTRIES.split(","))


def ask(ids, status, since):
    params = {"search_page_ids": json.dumps(ids), "ad_reached_countries": countries, "ad_active_status": status,
              "ad_delivery_date_min": since, "fields": m.FIELDS, "limit": 200}
    n = 0
    for _ in range(200):
        while True:
            try:
                d = m.call(params); break
            except m.TooMuchData:
                if params["limit"] <= 10: return n
                params["limit"] //= 2
        for a in d.get("data", []):
            n += 1
            r = m.total_reach(a)
            if r < KEEP: continue
            mem["ads"][a["id"]] = {"page": a.get("page_id"), "page_name": a.get("page_name"), "reach": r,
                                   "start": a["ad_delivery_start_time"][:10], "stop": (a.get("ad_delivery_stop_time") or "")[:10],
                                   "body": ((a.get("ad_creative_bodies") or [""])[0] or "")[:400],
                                   "title": ((a.get("ad_creative_link_titles") or [""])[0] or "")[:150],
                                   "caption": ((a.get("ad_creative_link_captions") or [""])[0] or "")[:100],
                                   "lang": a.get("languages") or [], "seen": TODAY.isoformat(),
                                   **{k: v for k, v in mem["ads"].get(a["id"], {}).items() if k in ("link", "collation", "media", "adheart")}}
        nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
        if not nxt or not (d.get("paging") or {}).get("next"): return n
        params["after"] = nxt
    return n


with Step(f"step 2 reach ({len(todo)} pages)") as s:
    total = 0
    for i in range(0, len(todo), 10):
        ids = todo[i:i + 10]
        old = [p for p in ids if p in mem["pages"]]
        new = [p for p in ids if p not in mem["pages"]]
        if new:
            total += ask(new, "ALL", since0)
        if old:
            last = min(mem["pages"][p]["asked"] for p in old)
            total += ask(old, "ACTIVE", since0)
            total += ask(old, "INACTIVE", max(since0, (dt.date.fromisoformat(last) - dt.timedelta(days=7)).isoformat()))
        for p in ids: mem["pages"][p] = {"asked": TODAY.isoformat()}
        save_memory(mem)
        if i % 100 == 0:
            print(f"  {i + len(ids)}/{len(todo)} pages, {total} ads seen, {len(mem['ads'])} kept, usage max {m.stats['max_usage_pct']}%", flush=True)
    s.note(f"{total} ads seen, {len(mem['ads'])} ads >= {KEEP} reach in memory")
