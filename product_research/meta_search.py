"""Search the Meta Ad Library API (ads_archive) without ever hitting Meta's rate limit.

The token is a network secret of the cloud environment: the proxy adds it to every request to
graph.facebook.com, so this script sends a placeholder. Elsewhere set META_TOKEN.

Rate limit: Meta reports usage as a percentage of a rolling one-hour allowance in the
X-Business-Use-Case-Usage header (call count, CPU time and total time). After every call this script:
  - below SLOW_AT (85%): runs at full speed;
  - from SLOW_AT: waits a little between calls;
  - from PAUSE_AT (95%): pauses (1 minute, or Meta's own wait time), then carries on.
A search is never cut short; it only takes longer. Meta's own rate-limit errors (codes 4, 17, 613, 80000+)
are treated the same way.

Cache: every ad seen is stored in data/meta_cache.jsonl (id -> latest record), and each query remembers
the newest start date it saw. The next run fetches running ads again (their reach grows) but only asks
for stopped ads that are new, so repeat searches cost little.

Modes (searches run in this order of value when combined in one plan file):
  python3 meta_search.py pages  <out_dir> <page_id> [<page_id> ...]   every ad of these Facebook pages (10 per call)
  python3 meta_search.py terms  <out_dir> "<term>" ["<term>" ...]      keyword search
  python3 meta_search.py plan   <out_dir> plan.json                    {"pages":[...], "terms":[...], "fillers":[...]}
  python3 meta_search.py resolve <out_dir> "<domain>[=Page name|Page name]" ...   find the Facebook pages that advertise a shop
                                                                       (saved in data/meta_pages.json)
Options: --countries FR,BE,... (default our 10 countries with reach data: 9 EU countries plus GB; CH has none)
         --since YYYY-MM-DD (default: 200 days ago) --min-reach 12000 --min-per-day 650 --max-pages 20
Writes <out_dir>/meta_ads.jsonl (ads passing the reach rules) and <out_dir>/meta_report.json
(lookups, highest usage %, seconds paused).
"""
import datetime as dt, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

API = "https://graph.facebook.com/v21.0/ads_archive"
COUNTRIES = "FR,BE,NL,DE,DK,SE,FI,AT,IE,GB"
FIELDS = ("id,page_id,page_name,ad_delivery_start_time,ad_delivery_stop_time,eu_total_reach,age_country_gender_reach_breakdown,"
          "ad_creative_link_captions,ad_creative_bodies,ad_creative_link_titles,languages")
# owner, 14 Dec: pause later (95%) and shorter (1 minute, or Meta's own wait time); env overrides META_SLOW_AT / META_PAUSE_AT
SLOW_AT = int(os.environ.get("META_SLOW_AT", 85))
PAUSE_AT = int(os.environ.get("META_PAUSE_AT", 95))
PAUSE_MIN = int(os.environ.get("META_PAUSE_MIN", 60))
CACHE = Path("data/meta_cache.jsonl")
STATE = Path("data/meta_state.json")
RATE_CODES = {4, 17, 32, 613, 80000, 80001, 80002, 80003, 80004, 80005, 80006, 80008, 80009, 80014}

stats = {"lookups": 0, "max_usage_pct": 0, "paused_seconds": 0, "errors": 0}


def usage_pct(headers):
    """Highest of Meta's usage percentages (call count, CPU time, total time) and the minutes to regain access."""
    pct, wait = 0, 0
    for h in ("X-Business-Use-Case-Usage", "X-App-Usage", "X-Ad-Account-Usage"):
        raw = headers.get(h)
        if not raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        items = [d] if "call_count" in d else [x for v in d.values() for x in (v if isinstance(v, list) else [v])]
        for x in items:
            pct = max(pct, *(int(x.get(k) or 0) for k in ("call_count", "total_cputime", "total_time")))
            wait = max(wait, int(x.get("estimated_time_to_regain_access") or 0))
    return pct, wait


def pause(seconds, why):
    print(f"  pausing {seconds}s ({why})", file=sys.stderr, flush=True)
    time.sleep(seconds)
    stats["paused_seconds"] += seconds


class TooMuchData(Exception):
    """Meta's "Please reduce the amount of data you're asking for": ask again with a smaller page."""


def call(params):
    tok = os.environ.get("META_TOKEN") or "proxy-injected"
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(30):
        try:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body, headers = json.load(r), r.headers
            stats["lookups"] += 1
            pct, wait = usage_pct(headers)
            stats["max_usage_pct"] = max(stats["max_usage_pct"], pct)
            if pct >= PAUSE_AT:
                pause(max(wait * 60, PAUSE_MIN), f"usage {pct}%")
            elif pct >= SLOW_AT:
                time.sleep(5 + (pct - SLOW_AT) * 3)
            return body
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf8", "ignore")
            try:
                code = json.loads(raw)["error"]["code"]
            except Exception:
                code = None
            stats["errors"] += 1
            if "reduce the amount of data" in raw:
                raise TooMuchData(raw[:200])
            if code in RATE_CODES or e.code == 429:
                pause(600, f"Meta rate limit (code {code})")
                continue
            if e.code >= 500 and attempt < 5:
                time.sleep(15 * (attempt + 1)); continue
            sys.exit(f"Meta API error {e.code}: {raw[:300]}")
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e:
            stats["errors"] += 1
            if attempt < 8:
                time.sleep(10 * (attempt + 1)); continue
            sys.exit(f"Meta API unreachable: {e}")
    sys.exit("Meta API: gave up after repeated rate-limit pauses")


def load_cache():
    c = {}
    if CACHE.exists():
        for line in CACHE.open():
            a = json.loads(line); c[a["id"]] = a
    return c


def total_reach(a):
    """EU reach plus UK reach. Meta's eu_total_reach leaves the UK out (and is empty for UK-only ads);
    the UK number is the sum of the GB part of the age/gender breakdown."""
    gb = sum(v for c in a.get("age_country_gender_reach_breakdown") or [] if c.get("country") == "GB"
             for g in c.get("age_gender_breakdowns") or [] for k, v in g.items() if k != "age_range")
    return (a.get("eu_total_reach") or 0) + gb


def allowed_reach(a, countries=COUNTRIES):
    """Reach in our countries only (PLAN.md rule 2, owner 18 Dec): the sum of the per-country parts of the
    age/gender breakdown for FR, BE, NL, DE, DK, SE, FI, AT, IE and GB. Reach in other EU countries
    (IT, ES, PL, RO, ...) is left out. An ad with 0 here did not run in our countries."""
    keep = set(countries.split(",") if isinstance(countries, str) else countries)
    return sum(v for c in a.get("age_country_gender_reach_breakdown") or [] if c.get("country") in keep
               for g in c.get("age_gender_breakdowns") or [] for k, v in g.items() if k != "age_range")


def run_query(base, key, opt, cache, state, keep):
    """Page through one query. Running ads are always fetched again (their reach keeps growing);
    stopped ads are only asked for if they started after what we saw last time (minus a week)."""
    passes = [("ALL", opt["since"])]
    if key in state:
        inc = max(opt["since"], (dt.date.fromisoformat(state[key]) - dt.timedelta(days=7)).isoformat())
        passes = [("ACTIVE", opt["since"]), ("INACTIVE", inc)]
    newest, today = state.get(key, opt["since"]), dt.date.today()
    for status, since in passes:
        params = dict(base, ad_reached_countries=json.dumps(opt["countries"]), ad_active_status=status,
                      ad_delivery_date_min=since, fields=FIELDS, limit=250)
        for _ in range(opt["max_pages"]):
            while True:                                # smaller pages when Meta says the answer is too big
                try:
                    d = call(params); break
                except TooMuchData:
                    if params["limit"] <= 25:
                        raise
                    params["limit"] //= 2
            for a in d.get("data", []):
                qs = set((cache.get(a["id"]) or {}).get("_queries", [])) | {key}
                cache[a["id"]] = dict(a, _queries=sorted(qs))
                newest = max(newest, a["ad_delivery_start_time"][:10])
            nxt = (d.get("paging") or {}).get("cursors", {}).get("after")
            if not nxt or not (d.get("paging") or {}).get("next"):
                break
            params["after"] = nxt
    state[key] = newest
    # keep every cached ad for this query that passes the reach rules (including ones fetched in earlier runs)
    for a in cache.values():
        if key not in a.get("_queries", []):
            continue
        start = a["ad_delivery_start_time"][:10]
        reach = total_reach(a)
        stop = (a.get("ad_delivery_stop_time") or today.isoformat())[:10]
        days = max((dt.date.fromisoformat(stop) - dt.date.fromisoformat(start)).days, 1)
        if start >= opt["since"] and reach >= opt["min_reach"] and reach / days >= opt["min_per_day"]:
            keep[a["id"]] = dict(a, _reach=reach, _days=days, _per_day=reach // days, _query=key)


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    mode, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[3:]]
    def opt(k, d, f=str):
        if k in args:
            i = args.index(k); v = f(args[i + 1]); del args[i:i + 2]; return v
        return d
    o = {"countries": opt("--countries", COUNTRIES).split(","),
         "since": opt("--since", (dt.date.today() - dt.timedelta(days=200)).isoformat()),
         "min_reach": opt("--min-reach", 12000, int), "min_per_day": opt("--min-per-day", 650, int),
         "max_pages": opt("--max-pages", 20, int)}
    cache, state, keep = load_cache(), (json.loads(STATE.read_text()) if STATE.exists() else {}), {}
    plan = {"pages": [], "terms": [], "fillers": []}
    if mode == "pages": plan["pages"] = args
    elif mode == "terms": plan["terms"] = args
    elif mode == "plan": plan.update(json.loads(Path(args[0]).read_text()))
    elif mode == "resolve":
        # each argument is a shop domain, optionally with known page names: "sunuris.com=Dr. Lea Schön|Corps & Vitalité"
        found = {}
        for arg in args:
            dom, _, names = arg.partition("=")
            terms = [dom.split(".")[0]] + [n for n in names.split("|") if n]
            pages = {}
            for t in terms:
                d = call({"search_terms": t, "ad_reached_countries": json.dumps(o["countries"]),
                          "ad_active_status": "ALL", "fields": "page_id,page_name,ad_creative_link_captions",
                          "limit": 250})
                for a in d.get("data", []):
                    # shops often show another domain in the ad (e.g. evolve-paris shows flxsn.fr), so a page
                    # also counts when its name is one of the known page names for this shop
                    if (dom.lower() in " ".join(a.get("ad_creative_link_captions") or []).lower()
                            or (a.get("page_name") or "").strip().lower() in {n.strip().lower() for n in names.split("|") if n}):
                        pages[a["page_id"]] = a.get("page_name")
            found[dom] = pages
            print(dom, pages, flush=True)
            old = json.loads(Path("data/meta_pages.json").read_text()) if Path("data/meta_pages.json").exists() else {}
            old.update(found)  # saved after every shop, so a crash loses nothing
            Path("data/meta_pages.json").write_text(json.dumps(old, indent=1, ensure_ascii=False))
    else:
        sys.exit(__doc__)
    # order of value: proven competitors' pages, then keywords, then filler searches
    for i in range(0, len(plan["pages"]), 10):
        ids = plan["pages"][i:i + 10]
        run_query({"search_page_ids": json.dumps(ids)}, "pages:" + ",".join(ids), o, cache, state, keep)
        save(cache, state, keep, out)
    for t in plan["terms"] + plan["fillers"]:
        run_query({"search_terms": t}, "terms:" + t, o, cache, state, keep)
        print(f"  {t}: {len(keep)} ads so far, {stats['lookups']} lookups, usage max {stats['max_usage_pct']}%",
              file=sys.stderr, flush=True)
        save(cache, state, keep, out)  # after every search word, so a crash or restart loses nothing
    save(cache, state, keep, out)
    rep = dict(stats, ads_kept=len(keep), cache_size=len(cache), date=dt.date.today().isoformat())
    (out / "meta_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep))


def save(cache, state, keep, out):
    CACHE.parent.mkdir(exist_ok=True)
    with CACHE.open("w") as f:
        for a in cache.values():
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))
    with (out / "meta_ads.jsonl").open("w") as f:
        for a in sorted(keep.values(), key=lambda a: -a.get("_reach", 0)):
            f.write(json.dumps(a, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
