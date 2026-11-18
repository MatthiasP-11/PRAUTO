"""Build one competitor's profile from Adheart, checked against Meta's Ad Library and the live funnel.

For a shop domain D:
 1. Adheart: every ad whose main link is on D -> Facebook pages, funnel hosts, funnel names (/slug/), shown
    addresses (link captions such as MAXEREC.FR), languages, active/stopped per ad.
 2. Adheart: every ad of D's biggest pages -> other shops those pages send traffic to (= other stores).
 3. Adheart: the top funnel names on other shops -> same owner (shares a page) or copycat competitor.
 4. Active check: Meta's Ad Library for the newest ads Adheart calls active, plus a sample of stopped ones
    (to measure how often Adheart and Meta agree), and the funnel link must still load.
Usage: python3 adheart_profile.py out.json domain [domain ...]
"""
import json, re, sys, urllib.parse, datetime as dt, concurrent.futures as cf
from collections import Counter, defaultdict
from adheart import shop_ads, page_ads, slug_ads
from build_competitors import root, host_of, funnelish, OWN
from meta_status import statuses

SKIP_ROOTS = {"facebook.com", "fb.me", "instagram.com", "fb.com", "messenger.com", "whatsapp.com", "wa.me",
              "google.com", "bit.ly", "linktr.ee", "youtube.com", "tiktok.com", "apple.com"}
NOT_SLUG = {"products", "collections", "pages", "blogs", "cart", "checkout", "", "fr", "de", "nl", "en", "it", "es"}


def link(a): return (a.get("funnel", {}).get("link", {}) or {})


def slug_of(u):
    parts = [p for p in urllib.parse.urlparse(u).path.split("/") if p]
    for i, p in enumerate(parts):
        if p.lower() in ("products", "collections") and i + 1 < len(parts): return parts[i + 1].lower()
        if p.lower() not in NOT_SLUG and not re.fullmatch(r"[a-z]{2}", p.lower()): return p.lower()
    return ""


def recent(a, days=3):
    d = a.get("activity", {}).get("lastActiveDate")
    return d and dt.date.fromisoformat(d) >= dt.date.today() - dt.timedelta(days=days)


def profile(D):
    ads = shop_ads(D)
    print(f"{D}: {len(ads)} ads on the shop", flush=True)
    pages, pg_ads, pg_act = {}, Counter(), Counter()
    hosts, slugs, slug_act, caps, langs, countries = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    slug_url = {}
    for a in ads:
        p = a.get("page", {}); pid = p.get("metaPageId")
        act = a.get("activity", {}).get("status") == "ACTIVE"
        if pid: pages[pid] = p.get("title", ""); pg_ads[pid] += 1; pg_act[pid] += act
        u = link(a).get("uri", ""); h = host_of(u)
        if root(h) != D: continue
        hosts[h] += 1
        s = slug_of(u)
        if s: slugs[s] += 1; slug_act[s] += act; slug_url.setdefault(s, u)
        c = (link(a).get("caption") or "").lower().strip()
        if c and root(c) != D: caps[c] += 1
        if a.get("content", {}).get("languageCode"): langs[a["content"]["languageCode"]] += 1
        for c2 in a.get("placement", {}).get("countries", []): countries[c2] += 1

    # 2. other shops of the same pages
    top_pages = [p for p, _ in pg_ads.most_common(8)]
    other = defaultdict(lambda: {"ads": 0, "active": 0, "pages": set(), "example": ""})
    with cf.ThreadPoolExecutor(3) as ex:
        for pid, pads in zip(top_pages, ex.map(page_ads, top_pages)):
            for a in pads:
                u = link(a).get("uri", ""); r = root(host_of(u))
                if not r or r == D or r in SKIP_ROOTS or r in OWN: continue
                o = other[r]; o["ads"] += 1; o["active"] += a.get("activity", {}).get("status") == "ACTIVE"
                o["pages"].add(pid); o["example"] = o["example"] or u
    print(f"  {len(top_pages)} pages checked, {len(other)} other shops on them", flush=True)

    # 3. same funnel name elsewhere
    same_name = {}
    for s, _ in slugs.most_common(3):
        if len(s) < 5: continue
        hits = defaultdict(lambda: {"ads": 0, "pages": set(), "example": ""})
        for a in slug_ads(s, exclude=D):
            u = link(a).get("uri", ""); r = root(host_of(u))
            if not r or r in SKIP_ROOTS or r in OWN or r == D: continue
            h = hits[r]; h["ads"] += 1; h["pages"].add(a.get("page", {}).get("metaPageId")); h["example"] = h["example"] or u
        same_name[s] = {r: {"ads": v["ads"], "shares_page": bool(v["pages"] & set(pages)), "example": v["example"]}
                        for r, v in sorted(hits.items(), key=lambda x: -x[1]["ads"])[:8]}

    # 4. active check
    act = sorted([a for a in ads if a.get("activity", {}).get("status") == "ACTIVE" and root(host_of(link(a).get("uri", ""))) == D],
                 key=lambda a: a.get("startDate", ""), reverse=True)
    stopped = [a for a in ads if a.get("activity", {}).get("status") != "ACTIVE"][:3]
    sample = act[:4] + stopped
    meta = statuses([a["metaAdId"] for a in sample])
    cmp_ = [{"ad": a["metaAdId"], "adheart": a["activity"]["status"], "meta": meta.get(a["metaAdId"], "UNKNOWN")} for a in sample]
    # funnel check: per funnel host, its most-used active link that is not a Shopify product/collection page
    by_host = defaultdict(Counter)
    for a in act:
        u = link(a).get("uri", "").split("?")[0]
        if "/products/" in u or "/collections/" in u: continue
        by_host[host_of(u)][u] += 1
    cands = [c.most_common(1)[0][0] for _, c in sorted(by_host.items(), key=lambda x: -sum(x[1].values()))][:3]
    cands += [link(a).get("uri") for a in act[:2]]
    live = {}
    for u in list(dict.fromkeys(cands))[:4]:
        live[u] = funnelish(u)
    meta_active = sum(1 for c in cmp_ if c["adheart"] == "ACTIVE" and c["meta"] == "ACTIVE")
    funnel_ok = any(v[0] >= 0 for v in live.values())
    proof = ""
    for u, (n, _) in live.items():
        if n >= 5: proof = u; break
    if not proof:
        for s, _ in slugs.most_common(4):
            n, cf_ = funnelish(slug_url[s]); live[slug_url[s]] = (n, cf_)
            if n >= 5: proof = slug_url[s]; break

    return {"domain": D, "ads": len(ads), "active_ads": len(act),
            "pages": [{"id": p, "name": pages[p], "ads": pg_ads[p], "active": pg_act[p]} for p, _ in pg_ads.most_common()],
            "hosts": hosts.most_common(), "slugs": [(s, n, slug_act[s], slug_url[s]) for s, n in slugs.most_common(12)],
            "captions": caps.most_common(15), "languages": langs.most_common(), "countries": countries.most_common(10),
            "other_stores": {r: {"ads": v["ads"], "active": v["active"], "pages": len(v["pages"]), "example": v["example"]}
                             for r, v in sorted(other.items(), key=lambda x: -x[1]["ads"])[:15]},
            "same_funnel_name": same_name, "meta_check": cmp_, "funnel_live": live,
            "active": bool(meta_active and funnel_ok), "meta_active": meta_active, "funnel_ok": funnel_ok, "proof": proof}


if __name__ == "__main__":
    out = {}
    for D in sys.argv[2:]:
        out[D] = profile(D)
        json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
    print("ok", len(out))
