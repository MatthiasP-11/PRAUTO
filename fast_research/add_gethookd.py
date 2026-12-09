"""Fast source (owner, 9 Dec, rule 46): adds GetHookd ads (product_research/gethookd_sweep.py output) to the flow E
memory, so the steps after Meta's step 2 can run when Meta is at its limit. GetHookd gives the Meta ad ID
(external_id), EU reach, start and end, page (brand.external_id) and the landing page. An ad already in the memory
keeps its data; only a higher reach is taken. The landing page is kept as gh_link; step 3 still asks Adheart.
    python3 fast_research/add_gethookd.py data/fast/gh_1209/gethookd.jsonl
"""
import json, sys
from urllib.parse import urlparse
from common import TODAY, load_memory, save_memory

mem = load_memory()
new = upd = 0
for line in open(sys.argv[1]):
    a = json.loads(line)
    i, r = str(a.get("external_id") or ""), int(a.get("eu_total_reach") or 0)
    if not i: continue
    b = a.get("brand") or {}
    if i in mem["ads"]:
        if r > mem["ads"][i]["reach"]: mem["ads"][i]["reach"] = r; upd += 1
        mem["ads"][i].setdefault("gh_link", a.get("landing_page") or "")
        continue
    mem["ads"][i] = {"page": str(b.get("external_id") or ""), "page_name": b.get("name") or "", "reach": r,
                     "start": (a.get("start_date") or "")[:10],
                     "stop": None if a.get("status") == "active" else (a.get("end_date") or "")[:10] or None,
                     "body": a.get("body") or "", "title": a.get("title") or "",
                     "caption": urlparse(a.get("landing_page") or "").netloc, "lang": [a.get("language")] if a.get("language") else [],
                     "seen": TODAY.isoformat(), "source": "gethookd", "gh_link": a.get("landing_page") or ""}
    new += 1
save_memory(mem)
print(f"GetHookd: {new} new ads, {upd} with a higher reach")
