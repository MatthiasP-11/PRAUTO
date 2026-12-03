"""Step 3: for every ad in the memory with at least 12,000 reach, ask Adheart (100 ad IDs per question) for
the real landing link, the creative group (same picture/video = same group), the media kind and whether Adheart
shows the creative (rule 27: Adheart link first). Ads asked once are not asked again.
    python3 fast_research/step3_links.py
"""
import concurrent.futures as cf, datetime as dt
from common import LOOKBACK, TODAY, Step, load_memory, save_memory
import adheart as A

mem = load_memory()
SINCE = (TODAY - dt.timedelta(days=LOOKBACK + 400)).isoformat()
todo = [i for i, a in mem["ads"].items() if a["reach"] >= 12000 and "adheart" not in a]


def ask(ids):
    q = "metaAdId = (" + " OR ".join(f'"{i}"' for i in ids) + f') startDate > "{SINCE}"'   # without a date Adheart only looks at recent ads
    got, tok = {}, None
    for _ in range(5):
        body = {"query": q, "pageSize": 100}
        if tok: body["pageToken"] = tok
        r = A._post("/advertisements:search", body)
        for x in r.get("advertisements", []):
            media = [m for m in x.get("media") or [] if isinstance(m, dict)]
            got[x["metaAdId"]] = {"link": ((x.get("funnel") or {}).get("link") or {}).get("uri", ""),
                                  "collation": (x.get("collation") or {}).get("id"),
                                  "media": sorted({m.get("type", "?") for m in media}),
                                  "video_s": max([m.get("durationSeconds") or 0 for m in media] or [0]),
                                  "preview": (media[0].get("previewUri") if media else ""),
                                  "has_media": bool(media)}
        tok = r.get("nextPageToken")
        if not tok: break
    return ids, got


with Step(f"step 3 Adheart links ({len(todo)} ads)") as s:
    found = 0
    with cf.ThreadPoolExecutor(4) as ex:
        for n, (ids, got) in enumerate(ex.map(ask, [todo[i:i + 100] for i in range(0, len(todo), 100)])):
            for i in ids:
                g = got.get(i)
                mem["ads"][i]["adheart"] = bool(g)
                if g: mem["ads"][i].update(g); found += 1
            if n % 10 == 0: save_memory(mem)
    save_memory(mem)
    s.note(f"Adheart knows {found} of {len(todo)} ads")
