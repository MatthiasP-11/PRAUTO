"""Flow C, build step 7 (mechanical part): groups a run's checked ads into product candidates for the judged step.

Input (data/ad_library/<run id>/): checked.jsonl (check_ads.py --fillers), funnels.jsonl (check_funnels.py);
data/ad_library/used_ads.json (used-ad record: the three research tabs + "Auto PR"); data/catalogue.json (ClickUp,
product_research/catalogue.py); the "Ad Library Research" tab (alr_rows) for flow C's own used ads.

What it does by rule (PLAN.md section 7):
  - product = competitor shop + product name from the landing address (locale and page words left out); the same
    product of the same competitor in other markets is one candidate (rules 37, 37a; German preferred).
  - Ad 1 (rules 1, 2, 4, 5, 5a, 6, 25): among ads that ran in the last 30 days (else 60, else 90; owner, 24 Nov), the highest-reach ad with >= 8 days, >= 20,000 reach, >= 1,000 per day, never
    used, whose funnel is Funnelish, online and not a quiz. If the best ad's funnel is offline, the next one.
  - the competitor's other ads for that product (rule 9, owner 28 Nov): >= 12,000 reach, no per-day minimum,
    never used, one per creative (Adheart's creative group, rule 13), highest reach first. Fillers from other
    competitors need >= 18,000 reach and >= 800 per day. A row that can't reach 5 such ads is dropped.
  - ClickUp matches by product name (rules 32-34, 40) and the order page's facts (rules 15-17, 28, 29).
Everything else (product rules 19, 20, 23, 24, angle and audience, fillers from other shops, relaunch proof, the
picture) is judged afterwards. Writes candidates.json and prints a short table. Writes nothing to the sheet.
    python3 ad_library_research/build_candidates.py --run-id C-2026-11-24-1
"""
import datetime as dt, json, re, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "competitor_list"), str(ROOT / "ad_library_research")]
import creatives as C                                  # noqa: E402

LOCALES = {"fr", "de", "dk", "fi", "ie", "nl", "se", "uk", "at", "ch", "be", "en", "no", "it", "es", "gb", "eu", "us"}
PAGE_WORDS = {"adv", "advertorial", "article", "art", "landing-page", "landing", "lander", "sp", "pp", "pre", "presell",
              "ontdek-nu", "sales-page", "blog", "listicle", "checkout", "order", "1", "2", "3", "bfcm", "lp"}
OWN_REACH, OWN_PER_DAY = 12000, 0                     # ads 2-6 from the same competitor (owner, 28 Nov)
FILL_REACH, FILL_PER_DAY = 18000, 800                 # fillers from other competitors: stronger (owner, 28 Nov)
EUR = {"USD": 0.92, "EUR": 1, "CHF": 1.07, "GBP": 1.17, "kr": 0.134, "DKK": 0.134, "SEK": 0.087, "NOK": 0.085}


def funnel_of(u):
    return (u or "").split("?")[0].split("#")[0].rstrip("/")


def product_of(u):
    parts = [p for p in re.sub(r"^https?://[^/]+", "", funnel_of(u)).lower().split("/") if p]
    rest = [p for p in parts if p not in LOCALES and p not in PAGE_WORDS and not re.fullmatch(r"-?\d{6,}", p)]
    name = rest[0] if rest else (parts[0] if parts else "")
    return re.sub(r"(?:[-_][a-z]?)?\d+$", "", name) or name     # comfortis2 -> comfortis, menorelief-a2 -> menorelief


def locale_of(u):
    parts = [p for p in re.sub(r"^https?://[^/]+", "", funnel_of(u)).lower().split("/") if p]
    return next((p.upper() for p in parts if p in LOCALES), "")


def eur(price):
    if not price:
        return None
    v, cur = price.split()
    return round(float(v) * EUR.get(cur, 1), 2)


GENERIC = {"product", "products", "pages", "lander", "advertorial", "article", "listicle", "offer", "sales", "breast",
           "wrinkle", "joints", "glasses", "cream", "serum"}


def ch_matches(funnel, prod, cat):
    """CH ClickUp tasks for this product: the same competitor funnel (host + first path part), or the product name
    (at least 6 letters, not a common word, from the funnel address) in a task's competitor links or product name."""
    from urllib.parse import urlparse
    def key(u):
        p = urlparse(str(u).strip().strip('"'))
        seg = [x for x in p.path.lower().split("/") if x]
        return p.netloc.lower().replace("www.", ""), seg[0] if seg else ""
    k = key(funnel)
    name = re.sub(r"(nl|de|uk|se|fi|fr|dk|gb)$", "", re.sub(r"[^a-z]", "", k[1]))
    out = []
    for c in cat:
        if c.get("market") != "CH":
            continue
        links = [c.get("comp_adv") or "", c.get("comp_pp") or ""]
        hay = re.sub(r"[^a-z0-9/ ]", " ", " ".join(links + [c.get("product") or "", c.get("name") or ""]).lower())
        if any(l and key(l) == k for l in links) or (len(name) >= 6 and name not in GENERIC and re.search(r"\b" + name, hay)):
            out.append({"sku": c["sku"], "product": c.get("product"), "status": c.get("status"), "url": c.get("url")})
    return out


def ad_countries(ids):
    """Reach per country of these ads, from Meta's age/country/gender breakdown in data/meta_cache.jsonl
    (CH has no reach figures in Meta's data, so a CH-only ad shows nothing here)."""
    out, cache = {}, ROOT / "data" / "meta_cache.jsonl"
    if not ids or not cache.exists():
        return out
    keys = {f'"id": "{i}"' for i in ids}
    with open(cache) as fh:
        for line in fh:
            if '"id": "' not in line[:40] or line[:40].split(",")[0][1:] not in keys:
                continue
            a = json.loads(line)
            cs = defaultdict(int)
            for c in a.get("age_country_gender_reach_breakdown") or []:
                for g in c.get("age_gender_breakdowns") or []:
                    cs[c.get("country")] += sum(v for k, v in g.items() if k != "age_range" and isinstance(v, int))
            out[a["id"]] = dict(cs)
    return out


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    ads = [json.loads(l) for l in open(d / "checked.jsonl")]
    funnels = {r["funnel"]: r for r in map(json.loads, open(d / "funnels.jsonl"))}
    u = json.loads((ROOT / "data" / "ad_library" / "used_ads.json").read_text())
    used = set(u["used"]["fb"]) | set(u["auto_pr_ids"])
    cat = json.loads((ROOT / "data" / "catalogue.json").read_text())
    for c in cat:
        used |= set(c.get("used_fb_ids") or [])
    try:
        from rx import rx
        for r in rx({"action": "alr_rows"}).get("rows", []):
            for k, v in r.items():
                used |= set(re.findall(r"(?:id=|/s_)(\d{8,})", str(v)))
    except Exception as e:
        print("flow C tab not read:", e)
    today = dt.date.today().isoformat()
    groups = defaultdict(list)
    for x in ads:
        if x.get("drop") or not x.get("landing"):
            continue
        groups[(x["landing_shop"], product_of(x["landing"]))].append(x)
    out = []
    for (shop, prod), xs in groups.items():
        fresh = [x for x in xs if x["ad_id"] not in used]
        n_used = len(xs) - len(fresh)
        ok = lambda x: (f := funnels.get(funnel_of(x["landing"]))) and f["funnelish"] and f["online"] and not f["quiz"]
        # owner, 24 Nov: recent winners first: Ad 1 ran in the last 30 days, else 60, else 90; nothing older
        def window(x):
            last = x["stop"] or today
            return next((w for w in (30, 60, 90) if last >= (dt.date.fromisoformat(today) - dt.timedelta(days=w)).isoformat()), None)
        cands = sorted([x for x in fresh if x["candidate"] and window(x)], key=lambda x: (window(x), -x["reach"]))
        ad1 = next((x for x in cands if ok(x)), None)
        why = ""
        if not cands:
            why = ("Ad 1 older than 90 days" if any(x["candidate"] and not window(x) for x in fresh) else
                   "no unused Ad 1 candidate" if any(x["candidate"] for x in xs) else "no Ad 1 candidate")
        elif not ad1:
            why = "every Ad 1 funnel is offline, not Funnelish or a quiz"
        if not ad1:
            out.append({"shop": shop, "product": prod, "drop": why, "ads": len(xs), "used": n_used})
            continue
        f = funnels[funnel_of(ad1["landing"])]
        seen, own = {ad1["creative_group"]}, []
        for x in sorted(fresh, key=lambda x: -x["reach"]):
            # owner, 28 Nov: ads 2-6 of the same competitor need at least 12,000 reach (no per-day minimum)
            if x["ad_id"] == ad1["ad_id"] or x["per_day"] < OWN_PER_DAY or x["reach"] < OWN_REACH or x["creative_group"] in seen:
                continue
            seen.add(x["creative_group"]); own.append(x)
        # rule 13 (owner, 25 Nov): no duplicate creatives, also when uploaded again under another ad ID
        fp = C.fingerprints([{"ad_id": x["ad_id"], "creative_preview": x.get("creative_preview")} for x in [ad1] + own if (x.get("format") or "").upper() != "VIDEO"], meta=False)
        own = C.dedupe([ad1] + own, fp)[0][1:]
        clickup = [{"sku": c["sku"], "market": c["market"], "product": c["product"], "status": c["status"], "url": c["url"]}
                   for c in cat if prod and len(prod) >= 4 and prod in re.sub(r"[^a-z0-9]", "", (c.get("product") or "").lower())]
        # owner, 27 Nov: check ClickUp first. A CH task whose competitor link is this funnel, or whose links or name
        # carry this product name, means the product was tested in CH (relaunch, not a new funnel; rule 32)
        ch_tested = ch_matches(f["funnel"], prod, cat)
        markets = sorted({locale_of(x["landing"]) or "" for x in xs} - {""})
        out.append({
            "shop": shop, "product": prod, "tier": ad1["tier"], "markets_seen": markets, "window": window(ad1),
            "funnel": f["funnel"], "adv_link": f["adv_link"], "pp_link": f["pp_link"], "cheapest": f["cheapest"],
            "cheapest_eur": eur(f["cheapest"]), "one_piece": f.get("one_piece", ""), "one_piece_eur": eur(f.get("one_piece")), "prices": f["prices"], "variants": f["variants"], "picture": f["picture"],
            "ad1": {k: ad1[k] for k in ("ad_id", "row_link", "row_link_source", "days", "reach", "per_day", "start", "stop",
                                         "live", "removed_by_meta", "page_name", "titles", "bodies", "languages", "format",
                                         "creative_preview", "landing")},
            "own_ads": [{k: x[k] for k in ("ad_id", "row_link", "days", "reach", "per_day", "titles", "format", "landing",
                                           "creative_preview")} for x in own[:8]],
            "ads_total": len(xs), "ads_used_before": n_used, "clickup": clickup[:6], "ch_tested": ch_tested[:4],
            "order_text": f["order_text"][:800], "adv_text": f["adv_text"][:500]})
    # rule 2a (owner, 27 Nov): German-language markets (DE, AT, CH) before English-language ones (GB, IE)
    countries = ad_countries({c["ad1"]["ad_id"] for c in out if c.get("ad1")})
    for c in out:
        if c.get("ad1"):
            cs = countries.get(c["ad1"]["ad_id"], {})
            tot = sum(cs.values()) or 1
            c["ad1"]["countries"] = dict(sorted(cs.items(), key=lambda kv: -kv[1])[:5])
            c["german"] = ((cs.get("DE", 0) + cs.get("AT", 0)) / tot >= 0.5 or "de" in (c["ad1"].get("languages") or [])
                           or c["shop"].rsplit(".", 1)[-1] in ("de", "at", "ch"))
    out.sort(key=lambda c: (bool(c.get("drop")), not c.get("german"), c.get("window") or 999, -(c.get("ad1") or {}).get("reach", 0)))
    (d / "candidates.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    live = [c for c in out if not c.get("drop")]
    print(f"{run_id}: {len(out)} products, {len(live)} with an Ad 1, {len(out) - len(live)} dropped")
    for c in live:
        a1 = c["ad1"]
        print(f"  {c['window']:>2}d {c['shop']:20} {c['product']:14} Ad1 {a1['days']:3}d {a1['reach']:>9,} ({a1['row_link_source']}) "
              f"own {len(c['own_ads'])} | {c['cheapest'] or '?':10} | ClickUp {len(c['clickup'])} | {c['markets_seen']} | "
              f"{'DE ' if c.get('german') else ''}{list(a1.get('countries', {}))[:3]}"
              f"{' | tested in CH: ' + ', '.join(sorted({str(t['sku']) for t in c['ch_tested']})) if c.get('ch_tested') else ' | NEW for CH'}")
    print("dropped:", {w: sum(1 for c in out if c.get("drop") == w) for w in {c.get("drop") for c in out if c.get("drop")}})


if __name__ == "__main__":
    main()
