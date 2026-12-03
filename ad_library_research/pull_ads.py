"""Flow C, build step 4: pulls the ads of the picked Facebook pages from the Meta Ad Library (PLAN.md section 5, steps 3-4).

For each shop in the picker's order (pick_pages.py), its due pages are asked for 10 at a time, with the speed
control of product_research/meta_search.py, so Meta's hourly limit is never hit (it pauses instead). It looks back
200 days, in our 10 countries with reach figures (9 EU countries plus GB; GB reach comes from Meta's per-country
breakdown, never counted twice).

Every ad is sorted to a shop by the web address it shows ("shown domain"): the shop itself, another shop on the
competitor list (pages are often shared by one competitor's shops, owner 23 Nov), a funnel host of a listed shop,
or else it stays with the shop whose page it came from, marked as an unknown address.
The shown domain is only the DISPLAY LINK the advertiser typed, not the landing page: it is often invented
(23 Nov: smartpower-uk.com, eyes-uk.com, fuel-uk.com, skin-uk.com and calmskin.uk on lavira-shop.com's pages do not
exist). So the shop here is a first guess; the ad checker (step 5) takes the real landing link from the public Ad
Library page or Adheart and sorts the ad again.

Ads Meta took down (their text is replaced by "This ad was run by an account or Page we later disabled" or
"This content was removed ...") are marked removed_by_meta: they show no creative and no address, so they can only
be used through Adheart (rule 27), and their shop is unknown.

Kept (written to ads.jsonl): ads with at least 12,000 reach (rule 9, owner 28 Nov; fillers need 18,000 and 800 a day). Among them, the Ad 1
candidates (rules 2 and 5): at least 8 days running, at least 20,000 reach, at least 1,000 reach per day.

Writes nothing to the sheet. Output in data/ad_library/<run id>/:
  ads.jsonl     every kept ad: shop, shown domain, page, start/stop, days, reach, reach per day, candidate, texts
  pages.json    one line per page checked, in the "Activity log" layout (the run writes these to the sheet later)
  done.json     shops finished, so a stopped run carries on where it stopped (same run id)
Run from the repo root:
  python3 ad_library_research/pull_ads.py --run-id C-2026-11-24-1 [--tier A] [--shops 20] [--candidates 40]
                                          [--niche Pets]
  --shops: stop after this many shops; --candidates: stop once this many Ad 1 candidates are found.
  --adheart-first (owner, 28 Nov: Meta's hourly allowance was the bottleneck): Adheart is asked first, for free,
  which of the shop's pages ran an ad for at least 8 days that was active in the last 90 days. Only those pages
  are asked from Meta (for reach). The other pages are logged "no recent long-running ads (Adheart)" without a
  Meta lookup. Adheart doesn't see every ad, so a few products can be missed; the speed gain is large.
"""
import datetime as dt, json, re, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list"), str(ROOT / "product_research")]
import meta_search as ms                               # noqa: E402
from pick_pages import pick, next_due, read_log, page_state  # noqa: E402
from sheet_state import read_rows, listed, first       # noqa: E402

LOOKBACK = 200
KEEP_REACH, KEEP_PER_DAY = 12000, 0                    # rule 9 (owner, 28 Nov): other ads of the same competitor
AD1_DAYS, AD1_REACH, AD1_PER_DAY = 8, 20000, 1000      # rule 5
REMOVED = re.compile(r"account or Page we later disabled|content was removed because it didn.t follow", re.I)
TWO_PART = {"co.uk", "com.au", "co.nz", "co.za", "com.br", "com.mx", "co.jp", "com.tr", "org.uk", "me.uk"}


def root(host):
    host = re.sub(r"^https?://", "", (host or "").strip().lower()).split("/")[0].split(":")[0]
    host = host[4:] if host.startswith("www.") else host
    parts = [p for p in host.split(".") if p]
    if len(parts) < 2:
        return ""
    n = 3 if ".".join(parts[-2:]) in TWO_PART and len(parts) >= 3 else 2
    return ".".join(parts[-n:])


def shown_domains(ad):
    out = []
    for c in ad.get("ad_creative_link_captions") or []:
        for w in re.findall(r"[a-z0-9][a-z0-9.-]*\.[a-z]{2,}", (c or "").lower()):
            r = root(w)
            if r and r not in out:
                out.append(r)
    return out


def owner_map(shops):
    """{domain: listed shop} for every listed shop and its funnel hosts (a listed shop always wins)."""
    m = {d: d for d in shops}
    for d, r in shops.items():
        for h in re.split(r"[,\s]+", r.get("Funnel hosts") or ""):
            h = root(h)
            if h and h not in m:
                m[h] = d
    return m


def adheart_pages(pages, today):
    """Pages (of `pages`) that Adheart shows with an ad of at least 8 active days, active in the last 90 days."""
    import adheart
    since = today - dt.timedelta(days=90)
    good = set()
    for i in range(0, len(pages), 10):
        ids = pages[i:i + 10]
        q = "page.metaPageId = (" + " OR ".join(f'"{x}"' for x in ids) + ")"
        for w in (f'startDate > "{today - dt.timedelta(days=200)}"',):
            for ad in adheart._search_window(f"{q} {w}", 20):
                act = ad.get("activity") or {}
                if (act.get("activeDays") or 0) >= AD1_DAYS and (act.get("lastActiveDate") or "") >= since.isoformat():
                    good.add((ad.get("page") or {}).get("metaPageId"))
    return [p for p in pages if p in good]


def facts(ad, today):
    start = dt.date.fromisoformat(ad["ad_delivery_start_time"][:10])
    stop_s = ad.get("ad_delivery_stop_time")
    stop = dt.date.fromisoformat(stop_s[:10]) if stop_s else today
    days = max((stop - start).days, 1)
    reach = ms.total_reach(ad)
    return start, stop_s is None or stop >= today, days, reach, reach // days


def main():
    a = sys.argv[1:]
    arg = lambda k, d=None, f=str: f(a[a.index(k) + 1]) if k in a else d
    run_id = arg("--run-id") or sys.exit(__doc__)
    ah_first = "--adheart-first" in a
    tier_only, max_shops, max_cand, niche = arg("--tier"), arg("--shops", 10 ** 9, int), arg("--candidates", 10 ** 9, int), arg("--niche")
    out = ROOT / "data" / "ad_library" / run_id
    (out / "_meta").mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    shops = listed(read_rows())
    owners = owner_map(shops)
    plan = pick(niche, today, allow_d=bool(arg("--shops-file")), recheck_all="--recheck-all" in a)
    queue = [q for q in plan["queue"] if not tier_only or q["tier"] in tier_only]
    if arg("--shops-file"):                          # only these shops, in the file's order (a JSON list of domains)
        want = json.loads(Path(arg("--shops-file")).read_text())
        pos = {d: i for i, d in enumerate(want)}
        queue = sorted((q for q in queue if q["shop"] in pos), key=lambda q: pos[q["shop"]])
    done = json.loads((out / "done.json").read_text()) if (out / "done.json").exists() else []
    pages_log = json.loads((out / "pages.json").read_text()) if (out / "pages.json").exists() else []
    log = read_log()
    o = {"countries": ms.COUNTRIES.split(","), "since": (today - dt.timedelta(days=LOOKBACK)).isoformat(),
         "min_reach": KEEP_REACH, "min_per_day": KEEP_PER_DAY, "max_pages": 40}
    cache, state = ms.load_cache(), {}               # state is not reused: every check looks back 200 days
    n_cand = sum(1 for line in open(out / "ads.jsonl") if json.loads(line)["candidate"]) if (out / "ads.jsonl").exists() else 0
    t0, n_shops = time.time(), 0
    print(f"{run_id}: {len(queue)} shops in the queue, {len(done)} already done in this run", flush=True)
    for q in queue:
        if q["shop"] in done:
            continue
        if n_shops >= max_shops or n_cand >= max_cand:
            break
        n_shops += 1
        per_page = {p: Counter() for p in q["pages"]}
        kept = []
        ask = q["pages"]
        if ah_first:
            try:
                ask = adheart_pages(q["pages"], today)
            except Exception as e:                     # Adheart down: fall back to Meta for every page
                print(f"     Adheart failed ({str(e)[:80]}), asking Meta for every page", flush=True)
        skipped = [p for p in q["pages"] if p not in ask]
        batches = [ask[i:i + 10] for i in range(0, len(ask), 10)]
        refused = []                                   # pages Meta refused even alone ("too much data")
        while batches:
            ids = batches.pop(0)
            key = "pages:" + ",".join(ids)
            keep = {}
            try:
                ms.run_query({"search_page_ids": json.dumps(ids)}, key, o, cache, state, keep)
            except ms.TooMuchData:
                if len(ids) > 1:                       # ask for the pages one by one instead
                    batches[:0] = [[p] for p in ids]
                else:
                    refused.append(ids[0])
                    print(f"     page {ids[0]}: Meta refused (too much data), not checked this run", flush=True)
                continue
            for ad in cache.values():                 # every ad of these pages, kept or not, for the log
                if key in ad.get("_queries", []) and ad.get("page_id") in per_page:
                    per_page[ad["page_id"]]["ads"] += 1
            for ad in keep.values():
                start, live, days, reach, per_day = facts(ad, today)
                dom = shown_domains(ad)
                mine = [owners[d] for d in dom if d in owners]
                shop = mine[0] if mine else q["shop"]
                cand = days >= AD1_DAYS and reach >= AD1_REACH and per_day >= AD1_PER_DAY
                # Meta replaces the texts of ads it took down; such an ad shows no creative and no address
                removed = any(REMOVED.search(t or "") for t in (ad.get("ad_creative_bodies") or []) + (ad.get("ad_creative_link_titles") or []))
                kept.append({"run_id": run_id, "shop": shop, "picked_for": q["shop"], "tier": q["tier"],
                             "shown_domain": ", ".join(dom), "unknown_domain": not mine,
                             "ad_id": ad["id"], "page_id": ad.get("page_id"), "page_name": ad.get("page_name"),
                             "start": start.isoformat(), "stop": (ad.get("ad_delivery_stop_time") or "")[:10],
                             "live": live, "removed_by_meta": removed, "days": days, "reach": reach, "per_day": per_day, "candidate": cand,
                             "link": f"https://www.facebook.com/ads/library/?id={ad['id']}",
                             "bodies": (ad.get("ad_creative_bodies") or [])[:2],
                             "titles": (ad.get("ad_creative_link_titles") or [])[:2],
                             "languages": ad.get("languages") or []})
                if cand:
                    per_page[ad.get("page_id")]["candidates"] += 1
            ms.save(cache, {}, {}, out / "_meta")     # keeps the ad cache between runs in this container
        with open(out / "ads.jsonl", "a") as f:
            for k in sorted(kept, key=lambda k: -k["reach"]):
                f.write(json.dumps(k, ensure_ascii=False) + "\n")
        for p in q["pages"]:
            c = per_page[p]
            if p in skipped:                           # Adheart: nothing recent that ran 8+ days
                pages_log.append({"Run ID": run_id, "Date": today.isoformat(), "Shop domain": q["shop"],
                                  "Facebook page ID": p, "Tier": q["tier"], "Ads pulled": 0, "Ad 1 candidates": 0,
                                  "Rows written": 0, "Result note": "no recent long-running ads (Adheart), Meta not asked",
                                  "Next check due": next_due(q["tier"], today, 0).isoformat()})
                continue
            if p in refused:                           # not checked: due again at the next run, not "no ads"
                pages_log.append({"Run ID": run_id, "Date": today.isoformat(), "Shop domain": q["shop"],
                                  "Facebook page ID": p, "Tier": q["tier"], "Ads pulled": 0, "Ad 1 candidates": 0,
                                  "Rows written": 0, "Result note": "not checked: Meta refused (too much data)",
                                  "Next check due": today.isoformat()})
                continue
            streak = 0 if c["ads"] else page_state(log.get(p, []), q["tier"], today)[2] + 1
            note = "no ads" if not c["ads"] else f"{c['ads']} ads, {c['candidates']} Ad 1 candidates"
            pages_log.append({"Run ID": run_id, "Date": today.isoformat(), "Shop domain": q["shop"],
                              "Facebook page ID": p, "Tier": q["tier"], "Ads pulled": c["ads"],
                              "Ad 1 candidates": c["candidates"], "Rows written": 0, "Result note": note,
                              "Next check due": next_due(q["tier"], today, streak).isoformat()})
        n_cand += sum(1 for k in kept if k["candidate"])
        done.append(q["shop"])
        (out / "pages.json").write_text(json.dumps(pages_log, indent=0, ensure_ascii=False))
        (out / "done.json").write_text(json.dumps(done))
        empty = sum(1 for p in q["pages"] if not per_page[p]["ads"] and p not in refused and p not in skipped)
        print(f"{n_shops:3}. {q['tier']} {q['shop']}: {len(q['pages'])} pages ({len(skipped)} skipped by Adheart, {empty} empty), "
              f"{sum(c['ads'] for c in per_page.values())} ads, {len(kept)} kept, "
              f"{sum(1 for k in kept if k['candidate'])} Ad 1 candidates | total {n_cand} candidates, "
              f"{ms.stats['lookups']} lookups, Meta usage max {ms.stats['max_usage_pct']}%, {time.time() - t0:.0f}s", flush=True)
    print(json.dumps(dict(ms.stats, shops=n_shops, candidates=n_cand, seconds=round(time.time() - t0))), flush=True)


if __name__ == "__main__":
    main()
