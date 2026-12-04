"""Step 1: which Facebook pages to ask about, from the competitor list (tab "Funnelish Competitors").

Pages = the "Facebook page IDs" of the shops in the chosen tiers (default A). Each page keeps the shop it came
from and the shop's other stores, so ads of one competitor on several shops are seen as one competitor.
Writes data/fast/pages.json. Reads the sheet only.
    python3 fast_research/step1_pages.py [--tiers ABC] [--no-discover]

Fix 1 (4 Dec): the competitor list's page IDs are incomplete (33 of the 79 sheet rows' Ad 1 pages were missing).
So Adheart is also asked which pages ran ads in the last DISCOVER_DAYS days that link to the shops or their
other stores (10 shops per question). A question stops paging when 3 pages of answers bring no new page.
"""
import concurrent.futures as cf, datetime as dt, json, re, sys
from common import DATA, TODAY, Step
import adheart as A

DISCOVER_DAYS = 60

tiers = sys.argv[sys.argv.index("--tiers") + 1] if "--tiers" in sys.argv else "A"
with Step(f"step 1 pages (tiers {tiers})") as s:
    from rx import rx
    rows = rx({"action": "read_tab", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
    head, rows = rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]
    dom = lambda v: str(v).split()[0].lower().replace("www.", "") if str(v).strip() else ""
    pages, shops = {}, {}
    for r in rows:
        d = dom(r["Shop domain"])
        others = [x.strip().lower().replace("www.", "") for x in str(r["Other stores (same competitor)"]).split(",") if x.strip()]
        shops[d] = {"tier": r["Tier"], "funnelish": r["Status"], "proven": r["Proven competitor"], "others": others,
                    "active": r["Active / not active"]}
        if r["Tier"] not in tiers:
            continue
        for p in re.findall(r"\d{6,}", str(r["Facebook page IDs"])):
            pages.setdefault(p, {"shops": []})["shops"].append(d)
    from_sheet = len(pages)
    if "--no-discover" not in sys.argv:
        doms = sorted({d for d in shops if shops[d]["tier"] in tiers} |
                      {o for d in shops if shops[d]["tier"] in tiers for o in shops[d]["others"]})
        since = (TODAY - dt.timedelta(days=DISCOVER_DAYS)).isoformat()

        def discover(group):
            q = "funnel.link.uri = (" + " OR ".join(f'"*{d}/*" OR "*.{d}*" OR "*//{d}*"' for d in group) + f') startDate > "{since}"'
            found, tok, dry, n = {}, None, 0, 0
            for _ in range(100):
                body = {"query": q, "orderBy": "startDate desc", "pageSize": 100}
                if tok: body["pageToken"] = tok
                try:
                    r = A._post("/advertisements:search", body)
                except Exception as e:
                    print("  discover failed:", group[0], str(e)[:80], flush=True); break
                new = 0
                for x in r.get("advertisements", []):
                    n += 1
                    pg = (x.get("page") or {}).get("metaPageId")
                    link = ((x.get("funnel") or {}).get("link") or {}).get("uri", "").lower()
                    shop = next((d for d in group if d in link), group[0])
                    if pg and pg not in found: found[pg] = shop; new += 1
                dry = 0 if new else dry + 1
                tok = r.get("nextPageToken")
                if not tok or dry >= 3: break
            return found, n

        added = seen = 0
        with cf.ThreadPoolExecutor(4) as ex:
            for found, n in ex.map(discover, [doms[i:i + 10] for i in range(0, len(doms), 10)]):
                seen += n
                for pg, shop in found.items():
                    if pg not in pages: added += 1
                    pages.setdefault(pg, {"shops": []})
                    if shop not in pages[pg]["shops"]: pages[pg]["shops"].append(shop)
                    pages[pg]["adheart"] = True
        s.note(f"Adheart: {len(doms)} shops and other stores, {seen} ads looked at, {added} pages not in the competitor list")
    (DATA / "pages.json").write_text(json.dumps({"tiers": tiers, "pages": pages, "shops": shops}))
    s.note(f"{len(pages)} pages ({from_sheet} from the competitor list) from {sum(1 for d in shops if shops[d]['tier'] in tiers)} shops")
