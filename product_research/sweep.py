"""Sweep AdTruffle for candidate ads under the owner's rules, past the 200-result cap.

The search returns at most ~200 ads per query, so the sweep slices: one query per niche, and when a
slice comes back full it continues with max_reach set just below the lowest reach seen (reach bands).
Every ad that passes the local rule check is opened in full (GET /v1/ads/{id}, free once unlocked).

Rules (owner, 2026-11-12): Funnelish landing page; delivered in FR BE NL GB IE DE DK SE FI AT CH;
own age >= 8 days; reach >= 20,000; reach per day >= 1,000; seen in the last 7 days.

Usage: python3 sweep.py <out_dir> [--max-new 1500] [--status active|any] [--seen-days 7]
Writes <out_dir>/sweep.jsonl (every ad seen), pass_ids.txt, details.jsonl, sweep_report.json.
Exit 1 with a message when the key is missing or the API refuses.
"""
import datetime as dt, json, subprocess, sys, time, urllib.request, urllib.error
from keys import secret
from pathlib import Path

API = "https://api.adtruffle.com/v1"
COUNTRIES = ["FR", "BE", "NL", "GB", "IE", "DE", "DK", "SE", "FI", "AT", "CH"]
NICHES = ["health", "beauty", "fashion", "jewelry", "pets", "home", "outdoor", "gadgets", "travel",
          "software", "kids", "hobby", "other"]


def key():
    return secret("ADTRUFFLE_KEY")


def call(method, path, k, body=None, tries=5):
    for i in range(tries):
        req = urllib.request.Request(API + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if int(r.headers.get("X-RateLimit-Remaining", "10")) < 3:
                    time.sleep(20)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(20 * (i + 1)); continue
            body_txt = e.read()[:300]
            if e.code == 400 and b"cursor_expired" in body_txt:
                return {"data": [], "next_cursor": None, "cursor_expired": True}  # the feed refreshed: keep what we have
            sys.exit(f"AdTruffle API error {e.code} on {path}: {body_txt!r}")
        except urllib.error.URLError as e:
            if i < tries - 1:
                time.sleep(10); continue
            sys.exit(f"AdTruffle API unreachable: {e}")


def passes(a, today, seen_days=7):
    try:
        age = (today - dt.date.fromisoformat(a["started_on"])).days
    except Exception:
        return "no start date"
    reach = a.get("reach") or 0
    if age < 8: return "age<8"
    if reach < 20000: return "reach<20k"
    if reach / max(age, 1) < 1000: return "reach/day<1k"
    if (a.get("last_seen_on") or "") < (today - dt.timedelta(days=seen_days)).isoformat(): return f"not seen {seen_days}d"
    return None


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    max_new = int(sys.argv[sys.argv.index("--max-new") + 1]) if "--max-new" in sys.argv else 1500
    status = sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else "active"
    seen_days = int(sys.argv[sys.argv.index("--seen-days") + 1]) if "--seen-days" in sys.argv else 7
    k = key(); today = dt.date.today()
    u0 = call("GET", "/usage", k)["data"]
    seen = {}
    base = {"status": status, "technologies": ["funnelish"], "countries": COUNTRIES,
            "min_reach": 20000, "running_days_min": 8, "limit": 25, "sort": "reach_desc"}
    slices = []
    for niche in NICHES:
        max_reach, band = None, 0
        while True:
            q = dict(base, niches=[niche])
            if max_reach is not None:
                q["max_reach"] = max_reach
            got, cursor, low = 0, None, None
            while True:
                d = call("POST", "/ads/search", k, dict(q, cursor=cursor) if cursor else q)
                for a in d.get("data", []):
                    got += 1
                    seen.setdefault(a["id"], a)
                    low = a["reach"] if low is None else min(low, a["reach"])
                cursor = d.get("next_cursor")
                if not cursor:
                    break
            slices.append({"niche": niche, "band": band, "max_reach": max_reach, "ads": got})
            # a full slice (~200) may be capped: continue below the lowest reach seen
            if got >= 190 and low and low > 20000 and len(seen) < max_new:
                max_reach, band = low - 1, band + 1
                continue
            break
    with open(out / "sweep.jsonl", "w") as f:
        for a in seen.values():
            f.write(json.dumps(a, ensure_ascii=False) + "\n")
    fails, ok = {}, []
    for a in seen.values():
        r = passes(a, today, seen_days)
        if r: fails[r] = fails.get(r, 0) + 1
        else: ok.append(a)
    ok.sort(key=lambda a: -a["reach"])
    (out / "pass_ids.txt").write_text("\n".join(a["id"] for a in ok))
    with open(out / "details.jsonl", "w") as f:
        for a in ok:
            d = call("GET", f"/ads/{a['id']}", k).get("data", {})
            d.pop("reach_history", None)
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    u1 = call("GET", "/usage", k)["data"]
    rep = {"seen": len(seen), "passing": len(ok), "fails": fails, "slices": slices,
           "stores_passing": len({a.get("store_domain") for a in ok}),
           "credits": {"period_used": [u0["period"]["used"], u1["period"]["used"]],
                       "api_daily": [u0["api_daily_unlocked"], u1["api_daily_unlocked"]]}}
    (out / "sweep_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k2: v for k2, v in rep.items() if k2 != "slices"}))


if __name__ == "__main__":
    main()
