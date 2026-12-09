"""Step 2: reach of every ad of the step 1 pages, from the Meta Ad Library, 10 pages per question.

First time for a page: all ads of the last LOOKBACK days. Next times: running ads again (their reach grows) and
stopped ads only since the last ask minus a week. Ads under KEEP reach are not kept. Memory saved after every
batch, so a stopped run goes on where it stopped (pages asked today are skipped).
    python3 fast_research/step2_reach.py [--only-new] [--max-pages N] [--all-pages]
"""
import datetime as dt, json, sys
from common import DATA, KEEP, LOOKBACK, TODAY, Step, load_memory, save_memory
import meta_search as m

pages = json.loads((DATA / "pages.json").read_text())["pages"]
mem = load_memory()
todo = [p for p in pages if mem["pages"].get(p, {}).get("asked") != TODAY.isoformat()]
# Page filter (owner, 8 Dec): pages whose ads mostly go to shops outside the competitor list are not asked.
# Run fast_research/page_filter.py first; --all-pages asks every page as before.
_pf = DATA / "page_filter.json"
if _pf.exists() and "--all-pages" not in sys.argv:
    _pf = json.loads(_pf.read_text())
    dropped = [p for p in todo if not _pf.get(p, {}).get("keep", True)]
    todo = [p for p in todo if _pf.get(p, {}).get("keep", True)]
    print(f"page filter: {len(dropped)} pages not asked", flush=True)
if "--only-new" in sys.argv:                  # pages never asked (e.g. the ones Adheart just found)
    todo = [p for p in todo if p not in mem["pages"]]
if "--max-pages" in sys.argv:
    todo = todo[:int(sys.argv[sys.argv.index("--max-pages") + 1])]
since0 = (TODAY - dt.timedelta(days=LOOKBACK)).isoformat()
countries = json.dumps(m.COUNTRIES.split(","))
# Light questions (3 Dec, after Meta's limit stopped tier A at 400 pages in 2 hours): no per-country breakdown (it
# made each question heavy) and up to 1,000 ads per question. Without the breakdown the UK reach is missing
# (eu_total_reach leaves the UK out); German markets come first (rule 2a), UK reach can be added for the short list.
FIELDS = "id,page_id,page_name,ad_delivery_start_time,ad_delivery_stop_time,eu_total_reach,ad_creative_link_captions,ad_creative_bodies,ad_creative_link_titles,languages"


class Refused(Exception):
    pass


def ask_each(ids, status, since):
    """Ask a group; when Meta refuses it, ask its pages one by one and skip (and note) a page that still fails."""
    try:
        return ask(ids, status, since)
    except Refused:
        if len(ids) == 1:
            refused.append(ids[0]); print("  Meta refuses page", ids[0], flush=True); return 0
        return sum(ask_each([p], status, since) for p in ids)


refused = []


def ask(ids, status, since):
    params = {"search_page_ids": json.dumps(ids), "ad_reached_countries": countries, "ad_active_status": status,
              "ad_delivery_date_min": since, "fields": FIELDS, "limit": 1000}
    n = 0
    for _ in range(200):
        while True:
            try:
                d = m.call(params); break
            except (m.TooMuchData, SystemExit) as e:   # 9 Dec: some page groups get Meta error 500 every time
                if isinstance(e, SystemExit) and "error 500" not in str(e): raise
                if params["limit"] <= 25: raise Refused(str(e)[:80])
                params["limit"] //= 4
        for a in d.get("data", []):
            n += 1
            r = a.get("eu_total_reach") or 0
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
            total += ask_each(new, "ALL", since0)
        if old:
            last = min(mem["pages"][p]["asked"] for p in old)
            total += ask_each(old, "ACTIVE", since0)
            total += ask_each(old, "INACTIVE", max(since0, (dt.date.fromisoformat(last) - dt.timedelta(days=7)).isoformat()))
        for p in ids: mem["pages"][p] = {"asked": TODAY.isoformat()}
        save_memory(mem)
        if i % 100 == 0:
            print(f"  {i + len(ids)}/{len(todo)} pages, {total} ads seen, {len(mem['ads'])} kept, usage max {m.stats['max_usage_pct']}%", flush=True)
    if refused: s.note(f"Meta refused {len(refused)} pages: {', '.join(refused[:10])}")
    s.note(f"{total} ads seen, {len(mem['ads'])} ads >= {KEEP} reach in memory")
