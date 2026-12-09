"""Step 4b (owner, 5 Dec): no duplicate pictures (PLAN.md rule 13). For every short-list row: Ad 1, then the same
competitor's other ads for the product (same shop and product in the link, or the same Adheart creative group),
highest reach first, at most one ad per picture (picture fingerprints, ad_library_research/creatives.py). Videos are
kept (the owner checks them by hand), but two videos with the same cover count as one (owner, 5 Dec, row 89).
Rows under 5 different ads are dropped. Rewrites data/fast/shortlist.json.
    python3 fast_research/step4b_pictures.py
"""
import json, re, sys
from urllib.parse import urlparse, unquote
from common import DATA, ROOT, Step, load_memory
sys.path[:0] = [str(ROOT / "ad_library_research")]
import creatives as C
import datetime as dt
from common import TODAY

OWN_PER_DAY = 470          # 9 Dec (owner): ads 2-6 at least 470 reach a day, like step 4


def per_day(x):
    end = dt.date.fromisoformat(x["stop"]) if x["stop"] else TODAY
    return x["reach"] / max(1, (min(end, TODAY) - dt.date.fromisoformat(x["start"])).days + 1)

LOC = {"uk", "de", "fr", "nl", "se", "dk", "fi", "be", "at", "ch", "ie", "en", "no", "it", "es", "pl", "nlbe", "ww"}


def host(u):
    h = urlparse(u or "").netloc.lower(); return h[4:] if h.startswith("www.") else h


def path_key(u):
    parts = [p for p in re.sub(r"[^a-z0-9/-]", "", unquote(urlparse(u or "").path.lower())).split("/") if p and p not in LOC]
    return parts[0] if parts else ""


with Step("step 4b pictures") as s:
    mem = load_memory()["ads"]
    S = json.loads((DATA / "shortlist.json").read_text())
    used = set(json.loads((DATA / "used_ads_raw.json").read_text())["fb"])
    for c in json.loads((ROOT / "data" / "catalogue.json").read_text()): used |= set(c.get("used_fb_ids") or [])
    sys.path.insert(0, str(ROOT / "competitor_list"))
    from rx import rx
    for row in rx({"action": "alr_rows"}).get("rows", []):     # ads already in "Ad Library Research" rows
        for v in row.values(): used |= set(re.findall(r"(?:id=|/s_)(\d{8,})", str(v)))
    # by shop, for speed
    byshop = {}
    for i, x in mem.items():
        if x["reach"] >= 12000 and x.get("link") and i not in used and per_day(x) >= OWN_PER_DAY:
            byshop.setdefault(host(x["link"]), []).append(i)
    out, dropped, fixed = [], 0, 0
    for r in S:
        ids = [x["id"] for x in r["ads"]]
        ad1 = ids[0]
        keys = {path_key(mem[i].get("link")) for i in ids}
        colls = {mem[i].get("collation") for i in ids} - {None}
        pool = [i for h, xs in byshop.items() if r["competitor"] in h for i in xs
                if i != ad1 and (path_key(mem[i]["link"]) in keys or mem[i].get("collation") in colls)
                and not ("VIDEO" in (mem[i].get("media") or []) and "de" not in (mem[i].get("lang") or []) and (mem[i].get("video_s") or 0) > 150)]
        pool.sort(key=lambda i: -mem[i]["reach"])
        cand = [{"ad_id": i, "creative_preview": mem[i].get("preview"), "format": "IMAGE"} for i in [ad1] + pool]
        fp = C.fingerprints(cand, meta=False)          # videos too: their cover picture
        kept = C.dedupe(cand, fp)[0][:6]               # all compared as pictures: same cover = same ad
        if [k["ad_id"] for k in kept] != ids: fixed += 1
        if len(kept) < 5: dropped += 1; continue
        r["ads"] = [{"id": k["ad_id"], "reach": mem[k["ad_id"]]["reach"], "media": mem[k["ad_id"]].get("media"),
                     "video_s": mem[k["ad_id"]].get("video_s"), "adheart": mem[k["ad_id"]].get("has_media", False),
                     "lang": mem[k["ad_id"]].get("lang")} for k in kept]
        r["no_picture"] = [k["ad_id"] for k in kept if fp.get(k["ad_id"]) is None]
        out.append(r)
    (DATA / "shortlist.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    s.note(f"short list {len(S)} -> {len(out)}: {fixed} rows had duplicate pictures or a better ad order, {dropped} dropped under 5 different ads")
