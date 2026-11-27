"""Fill the "Funnelish Competitors" tab in bulk.

For each shop domain: Adheart (all ads to the shop, the shop's pages and what else they advertise),
Meta's Ad Library (status of the newest ads + the running ads of the biggest pages), and a visit to the
funnel pages (what they run on). Each row is written to the sheet as soon as 5 are ready; progress is saved
in data/competitors/bulk_state.json, so a restart continues where it stopped.
Rules agreed with the owner:
  - shops from the proven competitor tabs are always listed (marked "Not Funnelish" when they are not);
  - shops found anywhere else are only listed when Funnelish is confirmed or probable (site could not be checked);
  - "Active" = Meta shows at least one running ad to the shop AND its funnel still loads.
Usage: python3 bulk_competitors.py proven_domains.json [--discover domains.json] [--limit N]
A missing proven_domains.json counts as an empty list. Which shops are proven, and which were checked before,
comes from the sheet and competitor_list/not_listed.jsonl (sheet_state.py), so a new session can carry on.
"""
import json, re, sys, time, glob, urllib.request, urllib.error, urllib.parse, datetime as dt
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from adheart import shop_ads, page_ads
from niche import niches
from junk import is_junk
from build_competitors import root, host_of, OWN, sheets_index
from found_in import found_in
from meta_status import statuses
from meta_pages_check import running_links

from rx import rx
from sheet_state import proven_sets, not_listed, note_not_listed, listed as listed_rows
from tier import tier

STATE = Path(next((a.split("=",1)[1] for a in sys.argv if a.startswith("--state=")), "data/competitors/bulk_state.json"))
TODAY = dt.date.today().isoformat()
# --dry-run=file.jsonl: the full check runs, but nothing goes to the sheet or to not_listed.jsonl; every result is
# saved to that file instead ("Found in" is filled later by write_dry.py, when the owner says the rows can go in)
DRY = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--dry-run=")), "")


def _dry(D, decision, r=None):
    with open(DRY, "a") as f: f.write(json.dumps({"domain": D, "decision": decision, "row": r}, ensure_ascii=False) + "\n")


def _not_listed(D, reason):
    if DRY: _dry(D, reason)
    else: note_not_listed(D, reason)
SKIP_ROOTS = {"facebook.com", "fb.me", "instagram.com", "fb.com", "messenger.com", "whatsapp.com", "wa.me", "google.com",
              "bit.ly", "linktr.ee", "youtube.com", "tiktok.com", "apple.com", "amazon.com", "shopify.com", "myshopify.com"}
SHOP_PATHS = ("products", "pages", "collections", "blogs", "cart", "checkouts", "search", "account")
GENERIC = re.compile(r"^(adv\d*|advertorial|lander\d*|landing|sales|page|sales-page|salespage|blog|listicle|quiz|v\d+|pp|"
                     r"offer|checkout|upsell|thank-you|thankyou|ty|home|index|presell|vsl|lp\d*|sl|sls|art|article|ppage|"
                     r"fr|de|nl|en|uk|es|it|be|ch|at|dk|se|no|fi|pl|pt|ie|eng|ger|test|new|copy|\d+)$")
SEO = {"products", "collections", "pages"}


def link(a): return a.get("funnel", {}).get("link", {}) or {}


def fetch(u):
    """-> dict(code, funnelish markers, shopify, heyflow, cloudflare). Reads error pages too."""
    r = {"code": 0, "fun": 0, "shopify": False, "heyflow": False, "cf": False, "parked": False, "size": 0}
    try:
        resp = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25)
        r["code"], h = resp.status, resp.read().decode("utf8", "ignore")
    except urllib.error.HTTPError as e:
        r["code"], h = e.code, e.read().decode("utf8", "ignore")
    except Exception:
        return r
    r["fun"] = h.lower().count("funnelish")
    r["shopify"] = "cdn.shopify" in h or "Shopify.theme" in h
    r["heyflow"] = "heyflow" in h.lower()
    r["cf"] = "Performing security verification" in h or "challenge-platform" in h
    r["size"] = len(h)
    title = (re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I) or [None, ""])[1].strip().lower()
    # parked, for sale, or an empty placeholder page (registrars often serve a near-empty page that loads by script)
    r["parked"] = bool(PARKED.search(h[:20000])) or len(h) < 3000 or title in ("loading...", "") and len(h) < 8000
    return r


PARKED = re.compile(r"for sale|buy this domain|parkingcrew|sedoparking|bodis\.com|afternic|dan\.com/|domain is parked|parked free", re.I)


def dns_funnelish(h):
    """True if the host (or its www. version) points to Funnelish's servers (CNAME domains.funnelish.com)."""
    for n in dict.fromkeys([h, h if h.startswith("www.") else "www." + h]):
        try:
            j = json.load(urllib.request.urlopen(f"https://dns.google/resolve?name={n}&type=CNAME", timeout=15))
        except Exception:
            continue
        if any("funnelish" in a.get("data", "").lower() for a in j.get("Answer", [])): return True
    return False


def path_parts(u):
    return [p for p in urllib.parse.urlparse(u).path.split("/") if p]


def funnel_style(u):
    p = path_parts(u)
    return bool(p) and p[0].lower() not in SHOP_PATHS and not re.fullmatch(r"[a-z]{2}", p[0].lower()) or \
        (len(p) > 1 and re.fullmatch(r"[a-z]{2}", p[0].lower()) and p[1].lower() not in SHOP_PATHS)


def product_name(u):
    p = path_parts(u)
    if p and p[0].lower() in SEO and len(p) > 1: cand = p[1]
    else: cand = next((x for x in p if not GENERIC.match(x.lower())), "")
    words = [re.sub(r"\d+$", "", w) for w in cand.replace("_", "-").split("-")]
    words = [w for w in words if w and not GENERIC.match(w.lower())]
    if not words or len(words) > 4 or len("".join(words)) < 5: return ""   # long SEO slugs say little; skip
    return " ".join(w if w != w.lower() else w.capitalize() for w in words)


def stem(D):
    s = D.split(".")[0]
    for pre in ("try-", "my-", "get", "shop-", "the"):
        if s.startswith(pre) and len(s) - len(pre) >= 4: s = s[len(pre):]
    return s if len(s) >= 4 else None


def profile(D):
    ads = shop_ads(D)
    if not ads: return {"domain": D, "ads": 0}
    pages, pg_ads, pg_act = {}, Counter(), Counter()
    hosts, prods, caps, langs, countries, vert = Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    host_urls = defaultdict(Counter); style = 0; on_shop = 0
    for a in ads:
        p = a.get("page", {}); pid = p.get("metaPageId")
        act = a.get("activity", {}).get("status") == "ACTIVE"
        if pid: pages[pid] = p.get("title", ""); pg_ads[pid] += 1; pg_act[pid] += act
        u = link(a).get("uri", "").split("?")[0]; h = host_of(u)
        if root(h) != D: continue
        on_shop += 1; hosts[h] += 1; host_urls[h][u] += 1 + 3 * act
        style += bool(funnel_style(u))
        n = product_name(u)
        if n: prods[n] += 1 + 3 * act
        c = (link(a).get("caption") or "").lower().strip().strip("/")
        if c and "." in c and root(c) != D: caps[c.replace("www.", "")] += 1
        lc = a.get("content", {}).get("languageCode")
        if lc: langs[lc] += 1
        for c2 in a.get("placement", {}).get("countries", []): countries[c2] += 1
        for v in a.get("verticals", []): vert[v] += 1

    # other shops advertised by the same pages; a page that sends traffic to many unrelated shops is treated as an agency page
    top_pages = [p for p, _ in pg_ads.most_common(8)]
    per_page = {}
    for pid in top_pages:
        c = Counter()
        for a in page_ads(pid):
            r = root(host_of(link(a).get("uri", "")))
            if r and r != D and r not in SKIP_ROOTS and r not in OWN: c[r] += 1
        per_page[pid] = c
    st = stem(D)
    same, maybe = Counter(), Counter()
    for pid, c in per_page.items():
        big = {r: n for r, n in c.items() if n >= 10}
        unrelated = [r for r in big if not (st and st in r)]
        agency = len(unrelated) > 5
        for r, n in big.items():
            (maybe if agency and not (st and st in r) else same)[r] += n

    # Meta checks
    act = sorted([a for a in ads if a.get("activity", {}).get("status") == "ACTIVE" and root(host_of(link(a).get("uri", ""))) == D],
                 key=lambda a: a.get("startDate", ""), reverse=True)
    stopped = [a for a in ads if a.get("activity", {}).get("status") != "ACTIVE"][:2]
    sample = act[:4] + stopped
    ms = statuses([a["metaAdId"] for a in sample])
    meta_cmp = [(a["activity"]["status"], ms.get(a["metaAdId"], "UNKNOWN")) for a in sample]
    newest = {}                                 # Meta page check: the pages with the newest ads to the shop
    for a in ads:
        pid = a.get("page", {}).get("metaPageId")
        if pid and root(host_of(link(a).get("uri", ""))) == D:
            newest[pid] = max(newest.get(pid, ""), a.get("activity", {}).get("lastActiveDate") or a.get("startDate", ""))
    chk_pages = sorted(newest, key=lambda p: (pg_act[p] > 0, newest[p]), reverse=True)[:4]
    pr = running_links(chk_pages)
    page_running = sum(1 for v in pr.values() for l in v["links"] if root(host_of(l)) == D)
    page_read = any(v["count"] is not None for v in pr.values())
    run_links = [l.split("?")[0] for v in pr.values() for l in v["links"] if root(host_of(l)) == D]

    # funnel pages: per host its most-used link (running ones first), plus a running link from Meta
    cands = []
    for h, _ in hosts.most_common(4):
        u = next((x for x, _ in host_urls[h].most_common() if funnel_style(x)), host_urls[h].most_common(1)[0][0])
        cands.append(u)
    cands = list(dict.fromkeys(run_links[:2] + cands))[:5]
    checks = {u: fetch(u) for u in cands}
    if not any(c["fun"] >= 5 for c in checks.values()):           # one more try per host: its home page
        for h, _ in hosts.most_common(2):
            checks[f"https://{h}/"] = fetch(f"https://{h}/")
    host_kind = {}
    for u, c in checks.items():
        h = host_of(u); k = ("Funnelish" if c["fun"] >= 5 else "Heyflow" if c["heyflow"] else "Shopify" if c["shopify"]
                             else "bot check" if c["cf"] else "offline" if not c["code"] or c["code"] >= 500 else None)
        if k and (host_kind.get(h) in (None, "offline", "bot check") or k == "Funnelish"): host_kind[h] = k
    proof = next((u for u, c in checks.items() if c["fun"] >= 5 and c["code"] == 200), "") or \
            next((u for u, c in checks.items() if c["fun"] >= 5), "")
    dns_fun = [h for h, _ in hosts.most_common(3) if dns_funnelish(h)]
    for h in dns_fun: host_kind[h] = "Funnelish"
    if not proof and dns_fun: proof = f"DNS: {dns_fun[0]} points to Funnelish's servers (domains.funnelish.com)"
    loads = any(c["code"] == 200 and (root(host_of(u)) == D) and not c["cf"] and not c["parked"]
                for u, c in checks.items() if u in run_links[:2] or u in cands)
    shop_niches = niches([a for a in ads if root(host_of(link(a).get("uri", ""))) == D],
                         lambda a: product_name(link(a).get("uri", "").split("?")[0]))
    return {"domain": D, "niches": shop_niches, "ads": len(ads), "on_shop": on_shop, "active_ads": len(act), "pages": pages, "pg_ads": pg_ads, "pg_act": pg_act,
            "hosts": hosts, "host_kind": host_kind, "products": prods, "caps": caps, "langs": langs, "countries": countries,
            "vert": vert, "same": same, "maybe": maybe, "meta_cmp": meta_cmp, "page_running": page_running,
            "page_read": page_read, "checks": checks, "proof": proof, "dns_fun": dns_fun, "loads": loads, "style": style}


def decide(P):
    any_fun = bool(P["proof"])
    # "Not Funnelish" when the shop's own pages load as a real site without Funnelish (and DNS doesn't point to
    # Funnelish); only offline, bot-checked, parked or empty placeholder pages count as "can't check"
    other_platform = any(c["code"] and c["code"] < 500 and not c["cf"] and not c["parked"] and root(host_of(u)) == P["domain"]
                         and (c["shopify"] or c["heyflow"] or c["size"] >= 3000) for u, c in P["checks"].items())
    if any_fun: status = "Funnelish confirmed"
    elif not other_platform: status = "Probably Funnelish (can't check)" if P["style"] >= 0.3 * max(P["on_shop"], 1) else "Probably not Funnelish (can't check)"
    else: status = "Not Funnelish"
    meta_active = sum(1 for a, m in P["meta_cmp"] if m == "ACTIVE")
    meta_read = any(m in ("ACTIVE", "INACTIVE", "GONE") for _, m in P["meta_cmp"])
    running = meta_active > 0 or P["page_running"] > 0
    if running and P["loads"]: active = "Active"
    elif running and not P["loads"]: active = "Not active"
    elif meta_read or P["page_read"] or not P["active_ads"]: active = "Not active"
    else: active = "Unclear"
    return status, active, meta_active


def row(P, found):
    D = P["domain"]; status, active, meta_active = decide(P)
    pids = [p for p, n in P["pg_ads"].most_common() if n >= 3][:25] or [p for p, _ in P["pg_ads"].most_common(5)]
    hk = P["host_kind"]
    hosts = ", ".join(f"{h} ({hk.get(h, 'not checked')})" for h, _ in P["hosts"].most_common(5))
    prods = ", ".join(n for n, _ in P["products"].most_common(5))
    mk = [c for c, _ in P["countries"].most_common(7)]; lg = [l for l, _ in P["langs"].most_common(4)]
    notes = [f"Adheart: {P['ads']:,} ads to this shop on {len(P['pages'])} Facebook pages ({P['active_ads']} running by Adheart)."]
    if active == "Active": notes.append(f"Meta: {max(meta_active, P['page_running'])} running ad(s) to the shop confirmed; funnel loads.")
    elif active == "Not active" and (meta_active or P["page_running"]): notes.append("Meta shows running ads, but the funnel does not load.")
    elif active == "Not active": notes.append("Meta: no running ads to the shop found.")
    else: notes.append("Meta could not be read, so activity is unclear.")
    if P.get("dns_fun") and not any(c["fun"] >= 5 for c in P["checks"].values()):
        notes.append("Funnelish proven by DNS: the shop's address points to Funnelish's servers.")
    if status.startswith("Probably"):
        parked = any(c["parked"] for c in P["checks"].values())
        notes.append("The domain is now parked or for sale, so the old funnel can't be checked." if parked else
                     "The funnel pages could not be checked (offline, removed, bot check or the domain now shows another site).")
    if P["caps"]: notes.append("Ads show other addresses: " + ", ".join(c for c, _ in P["caps"].most_common(6)) + ".")
    if P["maybe"]: notes.append("Shared page(s) also advertise " + ", ".join(r for r, _ in P["maybe"].most_common(6)) +
                                "; that looks like an agency page, so not listed as the same owner.")
    if len(pids) < len(P["pages"]): notes.append(f"Pages with fewer than 3 ads are left out.")
    return {"Shop domain": D, "Checked on": TODAY, "Status": status, "Active / not active": active,
            "Funnel hosts": hosts, "Funnelish proof (example link)": P["proof"],
            "Facebook page names": ", ".join(P["pages"][p] for p in pids if P["pages"][p]),
            "Facebook page IDs": ", ".join(pids), "Top product names": prods,
            "Other stores (same competitor)": ", ".join(r for r, _ in P["same"].most_common(10)),
            "Found in": ", ".join(found + ["Adheart"]),
            "Markets / languages": (", ".join(mk) or "?") + " / " + (", ".join(lg) or "?"),
            "Main niches": P.get("niches", ""),
            "Notes": " ".join(notes)}, status


KEEP_COLS = ["Facebook page names", "Facebook page IDs", "Top product names", "Other stores (same competitor)", "Found in"]


def main():
    args = sys.argv[1:]
    proven = json.load(open(args[0])) if Path(args[0]).exists() else []
    disc = json.load(open(args[args.index("--discover") + 1])) if "--discover" in args else []
    limit = int(args[args.index("--limit") + 1]) if "--limit" in args else 10 ** 9
    STATE.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else {"done": {}}
    existing = {"selure.de", "besque.co", "oylani.com", "evolve-paris.fr", "treduce.com",     # hand-checked test rows: not overwritten
                "lavira-shop.com", "morgeskin.com", "helior-france.com", "getnuvie.com",
                # marked Funnelish by the owner (2026-11-18): never re-checked
                "kylariblog.com", "zelevoria.com", "veltana.com", "miselorablog.com", "zelinablog.com",
                "amaliablog.com", "lorantia.com", "elverrashop.com", "calira-shop.com"}
    idx = sheets_index()
    if DRY:
        print(f"dry run: nothing is written to the sheet; results go to {DRY}", flush=True)
    elif not idx:
        # no copies of the research tabs: ask the sheet which tabs mention each shop (receiver step "find_shops")
        try:
            found_in(["example.com"])
        except RuntimeError as e:
            sys.exit(f"\"Found in\" cannot be filled: {e}")
        print("no copies of the research tabs: \"Found in\" comes from the sheet's own search (find_shops)", flush=True)
    # rows already in the tab are never overwritten: for those only a changed Status (with its proof) is written,
    # and a sentence is added to the end of the Notes
    sh = rx({"action": "read_tab", "tab": "Funnelish Competitors", "start": 1, "n": 5000})["rows"]
    listed = listed_rows(sh)
    core, extra = proven_sets(sh)       # other stores of proven shops count as proven (owner's rule)
    extra |= core
    skipped = not_listed()              # checked in an earlier run and left out: not checked again (unless proven)
    todo = [(d, True) for d in proven] + [(d, d in extra) for d in disc if d not in proven]
    buf, n = [], 0
    for D, is_proven in todo:
        prev = state["done"].get(D)
        if prev and not (is_proven and prev.startswith("not listed")) and prev != "not listed: Not Funnelish": continue
        if D in existing or D in OWN or n >= limit: continue
        if not prev and D in skipped and D not in listed and not is_proven: continue
        n += 1
        t0 = time.time()
        try:
            P = profile(D)
        except Exception as e:
            print(f"{D}: failed {str(e)[:100]}", flush=True); state["done"][D] = "error"; continue
        if not P["ads"]:
            state["done"][D] = "no ads"; _not_listed(D, "no ads"); print(f"{D}: no ads in Adheart, skipped", flush=True)
        else:
            found = []
            if DRY:
                pass                                 # filled by write_dry.py
            elif idx:
                for t, _, _ in idx.get(D, []):
                    if t not in found: found.append(t)
            else:
                found = found_in([D]).get(D, [])     # stops the run on failure; it restarts from the sheet
            r, status = row(P, found)
            r["Proven competitor"] = "Proven competitor" if is_proven else "Not proven competitor"
            r["Tier"] = tier(status, r["Proven competitor"], r["Active / not active"])
            r["Added on"] = TODAY          # only used for a new row: the receiver never changes a filled "Added on"
            old = listed.get(D)
            if old is not None:
                # existing row: refresh Status / Active / proof / hosts / date; list columns (shops, pages, page IDs,
                # products, other stores, sources) only get new items added, nothing already there is removed
                upd = {"Shop domain": D, "Checked on": r["Checked on"], "Status": status,
                       "Active / not active": r["Active / not active"], "Funnel hosts": r["Funnel hosts"] or old.get("Funnel hosts", ""),
                       "Funnelish proof (example link)": r["Funnelish proof (example link)"] or old.get("Funnelish proof (example link)", ""),
                       "Tier": tier(status, old.get("Proven competitor") or r["Proven competitor"], r["Active / not active"])}
                for col in KEEP_COLS:
                    # read_tab adds a cell's hidden links to its text ("iselle.net http://iselle.net"): leave them out,
                    # or the item looks new and is added a second time
                    have = [x.strip() for x in re.sub(r"\s+https?://\S+", "", old.get(col) or "").split(",") if x.strip()]
                    low = {x.lower() for x in have}
                    add = [x.strip() for x in (r.get(col) or "").split(",") if x.strip() and x.strip().lower() not in low]
                    if add: upd[col] = ", ".join(have + add)
                changes = []
                if old.get("Status") != status:
                    why = "DNS shows the shop's address points to Funnelish's servers" if P.get("dns_fun") else \
                          "the site now shows a parked or different page, so it can't be checked" if status.startswith("Probably") else \
                          "Funnelish found on the pages" if status == "Funnelish confirmed" else "another shop platform found on the pages"
                    changes.append(f"status changed from \"{old.get('Status')}\" to \"{status}\" ({why})")
                if old.get("Active / not active") and old.get("Active / not active") != r["Active / not active"]:
                    changes.append(f"activity changed from \"{old.get('Active / not active')}\" to \"{r['Active / not active']}\"")
                if changes:
                    upd["Notes"] = (old.get("Notes", "") + f" Rechecked {TODAY}: " + "; ".join(changes) + ".").strip()
                buf.append(upd)
                state["done"][D] = "updated: " + ("; ".join(changes) or "no change")
            elif D not in listed and is_junk(D) and status != "Funnelish confirmed":   # owner: leave random-looking addresses out
                state["done"][D] = "not listed: random-looking address"; _not_listed(D, state["done"][D])
            elif is_proven or status in ("Funnelish confirmed", "Probably Funnelish (can't check)"):
                state["done"][D] = status + " / " + r["Active / not active"]
                if DRY: _dry(D, state["done"][D], r)
                else: buf.append(r)
            else:
                state["done"][D] = "not listed: " + status + (" (v2 rule)" if status == "Not Funnelish" else "")
                _not_listed(D, state["done"][D])
            print(f"{D}: {state['done'][D]} ({time.time() - t0:.0f}s)", flush=True)
        if buf and DRY:              # dry run: an update of an existing row is only saved to the file
            for u in buf: _dry(u["Shop domain"], "update", u)
            buf = []
        if buf:                      # written right away, so a stopped run never loses a finished shop
            print("  sheet:", rx({"action": "comp_write", "rows": buf}), flush=True); buf = []
        STATE.write_text(json.dumps(state, indent=0))
    if buf and not DRY: print("  sheet:", rx({"action": "comp_write", "rows": buf}), flush=True)
    STATE.write_text(json.dumps(state, indent=0))
    print("finished", n, flush=True)


if __name__ == "__main__":
    main()
