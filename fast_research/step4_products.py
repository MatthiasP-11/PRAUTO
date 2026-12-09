"""Step 4: group the big ads by product, run the cheap checks first, and build the short list for Claude to judge.

Cheap checks, in this order (each product gets the first reason it fails; counts are printed):
  1. no landing link from Adheart            -> "no link"
  2. used ads (three research tabs, ClickUp, "Ad Library Research") are taken out ad by ad
  3. Ad 1 (rules 1-6): not used, ran in the last 30 days (else 60, else 90), >= 8 days, >= 20,000 reach, >= 1,000 a day
  4. ads 2-6 (rule 9, 28 Nov): the same competitor's other ads for the product, >= 12,000 and >= 470 a day (9 Dec); fillers from other
     competitors with the same product name >= 18,000 and >= 800 a day; one per picture (rule 13; videos with the
     same creative group are kept but marked, the owner checks videos); videos not in German longer than 150 s out
     (rule 42). Under 5 ads -> "under 5 ads"
  5. words in the ads that point to a rule (supplements 19, sleep pillow/seat cushion 24a, sex toys 20, nail fungus
     patches) -> marked, not dropped: Claude judges them
  6. ClickUp CH match -> Relaunch (SKU, status) or New funnel (rule 32); already in "Ad Library Research" -> marked
Slow checks (funnel page, price, variants, picture) come after, only on the short list.
Writes data/fast/shortlist.json and fast_research/shortlist.md (copy for the owner). Writes nothing to the sheet.
    python3 fast_research/step4_products.py
"""
import datetime as dt, json, re
from urllib.parse import unquote
from collections import Counter, defaultdict
from urllib.parse import urlparse
from common import DATA, ROOT, TODAY, Step, load_memory

SUPP = r"\b(kapsel\w*|capsule\w*|tablette\w*|tablet\w*|pill\w*|gumm(y|ies)|supplement\w*|nahrungserg\w*|pulver|powder|sirup|syrup|e-?book)\b"
FLAGS = {"supplement? (rule 19)": SUPP,
         "sleep pillow / seat cushion? (rule 24a)": r"(schlafkissen|sleep pillow|sitzkissen|seat cushion|kopfkissen)",
         "sex toy / erection aid? (rule 20)": r"(vibrat\w*|dildo|penis\w*pump|erektion\w*hilfe|cock ring)",
         "nail fungus patch? (owner 2 Dec)": r"(nagelpilz\w*\s*pflaster|fungus patch)"}


OWN_PER_DAY = 470

LOC = {"fr", "de", "dk", "fi", "ie", "nl", "se", "uk", "at", "ch", "be", "en", "no", "it", "es", "gb", "eu", "us", "pl",
       "ger", "eng", "deu", "fra", "nld", "int"}
SKIP = {"quiz", "products", "product", "collections", "pages", "adv", "advertorial", "article", "lander", "landing",
        "landing-page", "sp", "pp", "lp", "pre", "presell", "blog", "listicle", "checkout", "order", "offer", "sales-page", "try"}


def product_key(u):
    """Product name from the landing link, without country, language, version or page words:
    try.morgeskin.com/eye-bags-de -> eye-bags, /fi/comfortis2/advertorial -> comfortis, /products/talgbalsam -> talgbalsam."""
    path = re.sub(r"[^a-z0-9/_-]", "", unquote(urlparse(u or "").path.lower()))
    for part in [p for p in path.split("/") if p]:
        if part in SKIP or part in LOC: continue
        toks = [t for t in re.split(r"[-_]", part) if t and t not in LOC and not re.fullmatch(r"v?\d+|[a-z]?\d{4,}", t)]
        name = re.sub(r"\d+$", "", "-".join(toks))
        if len(name) >= 3 and name not in SKIP: return name
    return ""


GENERIC = {"product", "cream", "serum", "glasses", "joints", "wrinkle", "breast", "anti-wrinkle", "eye-bags", "young",
           "hair", "teeth", "pain", "sleep", "offer"}


def ch_match(link, prod, cat):
    """CH ClickUp cards for this product: a competitor link with the same shop and product name, or the product
    name (at least 5 letters, not a common word) in the card's competitor links, product name or task name."""
    h, out = host(link), []
    for c in cat:
        if c.get("market") != "CH": continue
        links = [str(c.get("comp_adv") or ""), str(c.get("comp_pp") or "")]
        same = any(l and host(l.strip().strip('"')) == h and product_key(l.strip().strip('"')) == prod for l in links)
        hay = " ".join(links + [c.get("product") or "", c.get("name") or ""]).lower()
        named = len(prod) >= 5 and prod not in GENERIC and re.search(r"(?<![a-z])" + re.escape(prod), hay)
        if same or named:
            out.append({"sku": c["sku"], "product": c.get("product"), "status": c.get("status"), "url": c.get("url"), "same_funnel": same})
    return sorted(out, key=lambda c: not c["same_funnel"])


def host(u):
    h = urlparse(u or "").netloc.lower()
    return h[4:] if h.startswith("www.") else h


def days(a):
    end = dt.date.fromisoformat(a["stop"]) if a["stop"] else TODAY
    return max(1, (min(end, TODAY) - dt.date.fromisoformat(a["start"])).days + 1)


with Step("step 4 products and cheap checks") as s:
    mem = load_memory()["ads"]
    P = json.loads((DATA / "pages.json").read_text())
    shops = P["shops"]
    # competitor = a shop and its other stores (union of the "Other stores" chains)
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for d, v in shops.items():
        for o in v["others"]: parent[find(o)] = find(d)
    # Fix 3 (4 Dec): only funnels on shops of the competitor list (the "other stores" chains also hold big brands,
    # gyms, Meta's own pages; 69 of the 73 sheet rows with a link have their funnel on a listed shop), and not in
    # ad_library_research/not_competitors.txt. The row's competitor is the funnel's own shop, not the chain's first shop.
    notcomp = {l.strip().lower() for l in (ROOT / "ad_library_research" / "not_competitors.txt").read_text().split() if l.strip()}
    def shop_of(h):
        for d in (h, ".".join(h.split(".")[-2:]), ".".join(h.split(".")[-3:])):
            if d in shops and d not in notcomp: return d
        return None
    def comp_of(h):
        for d in (h, ".".join(h.split(".")[-2:])):
            if d in parent or d in shops: return find(d)
        return h
    # used ads
    f = DATA / "used_ads_raw.json"
    if not f.exists():                         # rebuild after a wipe: the receiver's used-ad record (about 80 s)
        import urllib.request
        from keys import secret
        b = json.dumps({"action": "used_ads", "secret": secret("AUTO_PR_SECRET")}).encode()
        f.write_text(urllib.request.urlopen(urllib.request.Request(secret("AUTO_PR_URL"), b, {"Content-Type": "application/json"}), timeout=400).read().decode())
    used = set(json.loads(f.read_text())["fb"])
    cat = json.loads((ROOT / "data" / "catalogue.json").read_text())
    for c in cat: used |= set(c.get("used_fb_ids") or [])
    from rx import rx
    alr = rx({"action": "alr_rows"}).get("rows", [])
    in_tab = set()
    for r in alr:
        for v in r.values(): used |= set(re.findall(r"(?:id=|/s_)(\d{8,})", str(v)))
        for k in ("ADV/LIS link", "PP link"):
            if r.get(k): in_tab.add((shop_of(host(r[k])) or host(r[k]), product_key(r[k])))
    s.note(f"used ads {len(used)}, rows in tab {len(alr)}")

    groups, byname = defaultdict(list), defaultdict(list)
    no_link = not_listed = 0
    ads = []
    for i, a in mem.items():
        if a["reach"] < 12000: continue
        if not a.get("link"): no_link += 1; continue
        sh = shop_of(host(a["link"]))
        if not sh: not_listed += 1; continue
        a = dict(a, id=i, days=days(a), shop=sh, comp=comp_of(sh), prod=product_key(a["link"]))
        a["per_day"] = a["reach"] // a["days"]
        a["used"] = i in used
        ads.append(a)
    # one product under several article names on one shop: join names whose ads share a creative group (Adheart)
    # or the same ad headline (at least 12 letters); the name of the biggest ad is kept
    up = {}
    def fnd(x):
        up.setdefault(x, x)
        while up[x] != x: up[x] = up[up[x]]; x = up[x]
        return x
    seen_c, seen_t = {}, {}
    for a in sorted(ads, key=lambda a: -a["reach"]):
        k = (a["shop"], a["prod"]); fnd(k)
        for key, store in ((a.get("collation"), seen_c), ((a.get("title") or "").strip().lower(), seen_t)):
            if not key or (store is seen_t and (len(key) < 12 or "advertising standards" in key)): continue   # Meta's taken-down text
            key = (a["shop"], key)
            if key in store: up[fnd(k)] = fnd(store[key])  # first (biggest) name stays root
            else: store[key] = k
    merged = Counter()
    for a in ads:
        root = fnd((a["shop"], a["prod"]))
        if root[1] != a["prod"]: merged[(a["prod"], root[1])] += 1
        a["prod"] = root[1]
        groups[(a["shop"], a["prod"])].append(a)
        byname[a["prod"]].append(a)
    s.note(f"funnel shop not in the competitor list: {not_listed} ads; article names joined: {len(merged)}")

    why, out = Counter(), []
    for (shop, prod), xs in groups.items():
        comp = xs[0]["comp"]
        if not prod or len(prod) < 3: why["no product name in link"] += 1; continue
        if all("quiz" in x["link"].lower() for x in xs): why["quiz funnel (rule 6)"] += 1; continue
        fresh = [x for x in xs if not x["used"] and "quiz" not in x["link"].lower()]
        if not fresh: why["all ads used"] += 1; continue
        ad1 = None
        for win in (30, 60, 90):
            c = [x for x in fresh if x["days"] >= 8 and x["reach"] >= 20000 and x["per_day"] >= 1000
                 and (TODAY - dt.date.fromisoformat(x["stop"] or TODAY.isoformat())).days <= win]
            if c: ad1 = max(c, key=lambda x: x["reach"]); ad1["window"] = win; break
        if not ad1: why["no Ad 1 (8 days, 20k, 1,000 a day, last 90 days)"] += 1; continue

        def ok_video(x):
            de = "de" in [l.lower() for l in x.get("lang") or []]
            return not ("VIDEO" in x.get("media", []) and not de and x.get("video_s", 0) > 150)
        picks, groups_seen, notes = [ad1], {ad1.get("collation")}, []
        # 9 Dec (owner): ads 2-6 also need at least OWN_PER_DAY reach a day (row 88 SynKlar's ads at 255-573 a day
        # were too weak; approved rows had about 470-3,100 a day)
        own = sorted((x for x in fresh if x is not ad1 and x["reach"] >= 12000 and x["per_day"] >= OWN_PER_DAY and ok_video(x)),
                     key=lambda x: -x["reach"])
        fill = sorted((x for x in byname[prod] if x["comp"] != comp and not x["used"] and x["reach"] >= 18000
                       and x["per_day"] >= 800 and ok_video(x)), key=lambda x: -x["reach"])
        for x in own + fill:
            if len(picks) == 6: break
            same = x.get("collation") and x["collation"] in groups_seen
            if same and "VIDEO" not in x.get("media", []): continue          # same picture: keep the higher reach one
            if same: notes.append(f"ad {x['id']} may be the same video as another")
            if x["comp"] != comp: notes.append(f"filler {x['id']} from {x['comp']}")
            picks.append(x); groups_seen.add(x.get("collation"))
        if len(picks) < 5: why["under 5 ads"] += 1; continue

        text = " ".join((x.get("body", "") + " " + x.get("title", "")) for x in picks).lower()
        flags = [f for f, rx_ in FLAGS.items() if re.search(rx_, text)]
        if "/products/" in ad1["link"]: flags.append("shop product page, maybe own brand shop (rule 21a)")
        ch = ch_match(ad1["link"], prod, cat)
        if shops[shop]["funnelish"] in ("Not Funnelish", "Probably not Funnelish"): flags.append("shop not Funnelish")
        out.append({"competitor": shop, "group": comp, "product": prod, "funnel": ad1["link"].split("?")[0],
                    "shop_tier": shops[shop].get("tier", ""), "funnelish": shops[shop].get("funnelish", ""),
                    "ad1": {k: ad1[k] for k in ("id", "reach", "days", "per_day", "start", "stop", "window", "page_name")},
                    "ads": [{"id": x["id"], "reach": x["reach"], "media": x.get("media"), "video_s": x.get("video_s"),
                             "adheart": x.get("has_media", False), "lang": x.get("lang")} for x in picks],
                    "kind": "Relaunch" if ch else "New funnel", "clickup": ch[:3],
                    "in_tab": (shop, prod) in in_tab, "flags": flags, "notes": notes,
                    "text": (ad1.get("title", "") + " | " + ad1.get("body", ""))[:300]})
    out.sort(key=lambda r: -r["ad1"]["reach"])      # rule 5b
    (DATA / "shortlist.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    why["no link from Adheart (ads)"] = no_link
    why["funnel shop not in the competitor list (ads)"] = not_listed
    s.note(f"{len(groups)} products; short list {len(out)} (new to the tab {sum(not r['in_tab'] for r in out)}); dropped: " +
           ", ".join(f"{k} {v}" for k, v in why.most_common()))

    L = [f"# Short list {TODAY} (test version, not checked by hand yet)\n",
         "| # | Product | Shop (tier) | Kind | Ad 1 reach | Ads | Flags | In tab |", "|---|---|---|---|---|---|---|---|"]
    for n, r in enumerate(out, 1):
        k = r["kind"] + (" " + ", ".join(f"{c['sku']} ({c['status']})" for c in r["clickup"]) if r["clickup"] else "")
        L.append(f"| {n} | {r['product']} | {r['competitor']} ({r['shop_tier']}) | {k} | {r['ad1']['reach']:,} | {len(r['ads'])} | "
                 f"{'; '.join(r['flags'])} | {'yes' if r['in_tab'] else ''} |")
    (ROOT / "fast_research" / "shortlist.md").write_text("\n".join(L) + "\n")
