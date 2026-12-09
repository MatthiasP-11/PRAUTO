"""Step 5 (slow checks, short list only): opens every short-list funnel with the flow C funnel checker
(ad_library_research/check_funnels.py): online, Funnelish, order page, prices, 1-piece price, variants, quiz, picture.
Writes data/fast/funnels.json. Needs the Python package playwright (pip install playwright; Chromium is pre-installed).
    python3 fast_research/step5_funnels.py
"""
import asyncio, json, sys
from common import DATA, ROOT, Step
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
import check_funnels as cf

S = json.loads((DATA / "shortlist.json").read_text())
urls = sorted({r["funnel"].split("#")[0] for r in S})
# 9 Dec: funnels already opened in an earlier step 5 today are kept (--again opens all)
old = json.loads((DATA / "funnels.json").read_text()) if (DATA / "funnels.json").exists() and "--again" not in sys.argv else {}
import datetime as _dt
if old and _dt.date.fromtimestamp((DATA / "funnels.json").stat().st_mtime) != _dt.date.today(): old = {}
urls_new = [u for u in urls if u not in old]
with Step(f"step 5 funnel pages ({len(urls_new)} new of {len(urls)})") as s:
    res = asyncio.run(cf.run(urls_new)) if urls_new else []
    import re
    for r in res:                                       # owner, 5 Dec: the "Health Routine" brand is too branded
        _, h = cf.raw(r.get("pp_link") or r["funnel"])
        r["health_routine"] = len(re.findall(r"health ?routine", h, re.I))
    (DATA / "funnels.json").write_text(json.dumps({**old, **{r["funnel"]: r for r in res}}, ensure_ascii=False, indent=1))
    s.note(f"online {sum(r['online'] for r in res)}, Funnelish {sum(r['funnelish'] for r in res)}, order page {sum(bool(r['pp_link']) for r in res)}, "
           f"quiz {sum(r['quiz'] for r in res)}, bot check {sum(r['bot_check'] for r in res)}")
