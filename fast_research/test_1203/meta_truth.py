"""Test step 2: real reach from Meta for every ad of the Facebook pages in the Adheart pool (since 1 June)."""
import sys, json, time
sys.path.insert(0, 'product_research')
import meta_search as m

pool = json.load(open('data/adtest/pool.json'))
pages = json.load(open("data/adtest/test_pages.json"))
print(len(pages), "pages", flush=True)
out = {}
t = time.time()
for i in range(0, len(pages), 10):
    ids = pages[i:i + 10]
    params = {"search_page_ids": json.dumps(ids), "ad_reached_countries": json.dumps(m.COUNTRIES.split(",")),
              "ad_active_status": "ALL", "ad_delivery_date_min": "2026-06-01", "fields": m.FIELDS, "limit": 100}
    for _ in range(80):
        while True:
            try:
                d = m.call(params); break
            except m.TooMuchData:
                params["limit"] = max(10, params["limit"] // 2)
        for a in d.get("data", []):
            out[a["id"]] = {"reach": m.total_reach(a), "page": a.get("page_id"), "start": a["ad_delivery_start_time"][:10],
                            "stop": (a.get("ad_delivery_stop_time") or "")[:10]}
        nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
        if not nxt or not (d.get("paging") or {}).get("next"): break
        params["after"] = nxt
    print(i + 10, "pages", len(out), "ads", m.stats, round(time.time() - t), "s", flush=True)
    json.dump(out, open('data/adtest/meta_truth.json', 'w'))
print("done", len(out), m.stats, round(time.time() - t), "s")
