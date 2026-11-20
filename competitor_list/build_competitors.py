"""Gather the evidence for each competitor shop (domain) from every source, for the Funnelish Competitors tab.

Sources: the dumped tabs of both spreadsheets (data/competitors/sheets/), ClickUp (data/catalogue.json),
AdTruffle (store record + store ads, saved sweep), GetHookd (saved sweeps), resolved Ad Library pages
(data/competitors/ad_resolved.json) and the Meta API (every ad of the shop's Facebook pages).
Usage: python3 build_competitors.py evidence.json domain [domain ...]
"""
import json, re, sys, glob, datetime as dt, urllib.request, urllib.parse, concurrent.futures as cf
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "product_research"))  # sweep.py: the AdTruffle client
from sweep import call as at_call, key as at_key

TWO = {"co.uk", "com.au", "co.za", "com.br"}
def root(host):
    host = (host or "").lower().split(":")[0].strip(".")
    p = host.split(".")
    return ".".join(p[-3:]) if ".".join(p[-2:]) in TWO else ".".join(p[-2:])
def host_of(u):
    u = u.strip()
    return urllib.parse.urlparse(u if "//" in u else "//" + u).netloc.lower()

URL = re.compile(r"https?://[^\s\"'<>,]+|(?<![\w.@])(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s\"'<>,]*)?", re.I)
PAGEID = re.compile(r"view_all_page_id=(\d+)")
ADID = re.compile(r"ads/library/\?[^\s\"]*?\bid=(\d+)")
OWN = {"michelle-smit.com", "mynuvira.ch", "mynuvira-us.com"}


def sheets_index():
    idx = defaultdict(list)          # root domain -> [(tab, row)]
    for f in glob.glob("data/competitors/sheets/*.json"):
        d = json.load(open(f)); tab = ("Tracker: " if d["book"] == "tracker" else "") + d["tab"].strip()
        hdr = [c.strip().lower() for c in (d["rows"][0] if d["rows"] else [])]
        for row in d["rows"][1:]:
            roots = set()
            for c in row:
                for u in URL.findall(str(c)):
                    h = host_of(u)
                    if "facebook.com" in h or "." not in h: continue
                    roots.add(root(h))
            for r in roots: idx[r].append((tab, hdr, row))
    return idx


def funnelish(u):
    try:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read().decode("utf8", "ignore")
        return h.count("img.funnelish.com"), "Performing security verification" in h
    except Exception as e:
        return -1, False


def meta_pages(page_ids):
    from meta_search import call as mcall, FIELDS
    ads = []
    ids = list(page_ids)
    since = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    for i in range(0, len(ids), 10):
        params = {"search_page_ids": json.dumps(ids[i:i + 10]), "ad_reached_countries": json.dumps("FR,BE,NL,DE,DK,SE,FI,AT,IE".split(",")),
                  "ad_active_status": "ALL", "ad_delivery_date_min": since, "limit": 250,
                  "fields": "id,page_id,page_name,eu_total_reach,ad_creative_link_captions,ad_creative_link_titles"}
        for _ in range(2):
            d = mcall(params); ads += d.get("data", [])
            nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
            if not nxt or not (d.get("paging") or {}).get("next"): break
            params["after"] = nxt
    return ads


def main():
    out, doms = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith("--")]
    S = sheets_index()
    cat = json.load(open("data/catalogue.json"))
    resolved = json.load(open("data/competitors/ad_resolved.json")) if Path("data/competitors/ad_resolved.json").exists() else {}
    at_ads = [json.loads(l) for l in open("data/competitors/at_ads.jsonl")] if Path("data/competitors/at_ads.jsonl").exists() else []
    at_pages = json.load(open("data/competitors/at_pages.json")) if Path("data/competitors/at_pages.json").exists() else {}
    gh = []
    for f in glob.glob("data/**/gethookd.jsonl", recursive=True):
        gh += [json.loads(l) for l in open(f)]
    k = at_key()
    ev = {}
    for D in doms:
        e = {"domain": D, "sources": Counter(), "page_ids": {}, "ad_ids": set(), "urls": Counter(), "titles": Counter(),
             "countries": Counter(), "languages": Counter(), "niches": Counter(), "products": Counter()}
        # spreadsheets
        for tab, hdr, row in S.get(D, []):
            e["sources"][tab] += 1
            name_col = next((i for i, h in enumerate(hdr) if "page name" in h), None)
            for c in row:
                for p in PAGEID.findall(str(c)): e["page_ids"].setdefault(p, row[name_col].strip() if name_col is not None and name_col < len(row) else "")
                e["ad_ids"].update(ADID.findall(str(c)))
                for u in URL.findall(str(c)):
                    if root(host_of(u)) == D: e["urls"][u.split("?")[0]] += 1
            ccol = next((i for i, h in enumerate(hdr) if h == "country"), None)
            if ccol is not None and ccol < len(row) and row[ccol].strip(): e["countries"][row[ccol].strip()] += 1
        # ClickUp
        for t in cat:
            links = " ".join(str(t.get(x) or "") for x in ("comp_adv", "comp_pp"))
            if any(root(host_of(u)) == D for u in URL.findall(links)):
                e["sources"]["ClickUp"] += 1
                e["products"][t.get("product") or ""] += 0
                for u in URL.findall(links):
                    if root(host_of(u)) == D: e["urls"][u.split("?")[0]] += 1
                e["ad_ids"].update((t.get("used_fb_ids") or [])[:2])
        # AdTruffle
        try:
            st = at_call("GET", f"/stores/{D}", k).get("data") or {}
        except SystemExit:
            st = {}
        if st:
            e["sources"]["AdTruffle"] += 1
            for n in st.get("niches", []): e["niches"][n["niche"]] += n.get("share", 0)
            e["at_pages"] = [(p["id"], p["name"]) for p in st.get("pages", [])]
            e["at_tech"] = st.get("technologies")
            try:
                sa = at_call("GET", f"/stores/{D}/ads?limit=25", k).get("data") or []
            except SystemExit:
                sa = []
        else:
            sa = []
        for a in sa + [a for a in at_ads if root(a.get("store_domain") or a.get("landing_domain") or "") == D]:
            if a.get("landing_url"): e["urls"][a["landing_url"].split("?")[0]] += a.get("reach") or 1
            if a.get("product_type"): e["titles"][a["product_type"]] += a.get("reach") or 1
            for c in a.get("countries") or []: e["countries"][c] += 1
            if a.get("language"): e["languages"][a["language"]] += 1
            if a.get("niche"): e["niches"][a["niche"]] += 1
            pid = (a.get("page") or {}).get("id")
            if pid in at_pages and at_pages[pid].get("meta_ad"): e["ad_ids"].add(at_pages[pid]["meta_ad"])
        # GetHookd
        for a in gh:
            if root(host_of(a.get("landing_page") or "")) != D: continue
            e["sources"]["GetHookd"] += 1
            b = a.get("brand") or {}
            if b.get("external_id"): e["page_ids"].setdefault(str(b["external_id"]), b.get("name") or "")
            e["urls"][a["landing_page"].split("?")[0]] += a.get("eu_total_reach") or 1
            if a.get("title"): e["titles"][a["title"]] += a.get("eu_total_reach") or 1
            for c in a.get("countries") or []: e["countries"][c] += 1
            if a.get("language"): e["languages"][a["language"]] += 1
        ev[D] = e
    # resolve every ad id we hold (Ad Library pages) -> page ids + landings
    need = sorted({i for e in ev.values() for i in e["ad_ids"]} - set(resolved))
    if need:
        Path("data/competitors/_need.json").write_text(json.dumps(need))
        import subprocess; subprocess.run([sys.executable, "resolve_ads.py", "data/competitors/_need.json"], check=False)
        resolved = json.load(open("data/competitors/ad_resolved.json"))
    for D, e in ev.items():
        for i in e["ad_ids"]:
            r = resolved.get(i) or {}
            land = r.get("landing", "")
            if r.get("page_id") and (not land or root(host_of(land)) == D):
                e["page_ids"].setdefault(r["page_id"], r.get("page_name", ""))
                if r.get("page_name") and not e["page_ids"][r["page_id"]]: e["page_ids"][r["page_id"]] = r["page_name"]
            if land and root(host_of(land)) == D: e["urls"][land.split("?")[0]] += 1
        # Meta: every ad of these pages (captions show other domains of the same competitor; link titles show products)
        print("meta", D, len(e["page_ids"]), "pages", flush=True)
        ads = meta_pages(e["page_ids"].keys()) if e["page_ids"] and "--no-meta" not in sys.argv else []
        e["meta_ads"] = len(ads)
        caps, mtitles = Counter(), Counter()
        for a in ads:
            r = a.get("eu_total_reach") or 0
            for c in a.get("ad_creative_link_captions") or []: caps[c.lower().strip()] += r
            for t in a.get("ad_creative_link_titles") or []: mtitles[t.strip()[:80]] += r
            if a.get("page_id") in e["page_ids"] and not e["page_ids"][a["page_id"]]: e["page_ids"][a["page_id"]] = a.get("page_name", "")
        e["meta_captions"] = caps.most_common(12); e["meta_titles"] = mtitles.most_common(15)
        # Funnelish proof: try the best funnel-looking URLs of this shop
        urls = [u for u, _ in e["urls"].most_common(40) if u.startswith("http")]
        urls = sorted(urls, key=lambda u: ("/products/" in u or "/collections" in u, -e["urls"][u]))[:8]
        with cf.ThreadPoolExecutor(8) as ex:
            e["fun_checks"] = dict(zip(urls, ex.map(funnelish, urls)))
    for e in ev.values():
        e["ad_ids"] = sorted(e["ad_ids"])
        for kk in ("sources", "urls", "titles", "countries", "languages", "niches", "products"):
            e[kk] = Counter(e[kk]).most_common(25)
    Path(out).write_text(json.dumps(ev, indent=1, ensure_ascii=False))
    print("ok", len(ev))


if __name__ == "__main__":
    main()
