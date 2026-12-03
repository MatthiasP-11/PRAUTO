"""Flow C, build step 3: picks the Facebook pages a run checks, in the owner's order (PLAN.md section 5, step 2).

  - A page is due when it was never checked, or its next check date in the "Activity log" has come.
    Gap after a check: 7 days (tiers A and B), 14 days (C), 30 days (D). A page with no ads: 30 days, and 90 days
    when it was empty twice in a row (owner, 23 Nov). An empty page is never skipped; when one is still empty after
    its 90-day check, the owner is asked whether to start skipping such pages (shown in the summary).
  - Order: tier A, then B, then C, then D. No D page until every A, B and C page has been checked once.
  - Inside a tier: the owner's winners and the shops on the owner's proven lists (winning_funnels_seed.csv) first,
    then the shops with the most Facebook pages.
  - Shop by shop: all due pages of a shop come together. A page shared by several shops (the same competitor's
    pages, owner 23 Nov) is pulled once, with the first of its shops; the later shops are told it is already pulled.
  - A shop without a Facebook page ID is listed under "no_page" (noted in the log by the run, then skipped).

Reads only (the competitor list and the activity log); writes nothing to the sheet.
    python3 ad_library_research/pick_pages.py                 # dry run: summary and the first 15 shops
    python3 ad_library_research/pick_pages.py --niche Heating # only shops whose "Main niches" mention this word
    python3 ad_library_research/pick_pages.py --out data/ad_library/queue.json   # also saves the whole queue
"""
import csv, datetime as dt, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "competitor_list"))
from rx import rx                                      # noqa: E402
from sheet_state import read_rows, listed, seed_domains  # noqa: E402
from tier import row_tier                              # noqa: E402

LOG_TAB = "Activity log"
TIERS = "ABCD"
GAP = {"A": 7, "B": 7, "C": 14, "D": 30}
NO_ADS_GAP, NO_ADS_AGAIN_GAP = 30, 90
NO_ADS = "no ads"                                      # how the run writes an empty page in "Result note"
# winners the owner named (CLAUDE.md, "Proven competitor"); the seed list holds the owner's proven funnels
OWNER_WINNERS = {"qartel.co", "lioralife.com", "aromaevasion.com", "bewegungsmeister.de", "alluria.de",
                 "vitanorr.com", "karlundlina.de"}
PAGE_ID = re.compile(r"\b\d{6,}\b")


SKIP_SHOPS = {l.strip() for l in open(Path(__file__).resolve().parent / "not_competitors.txt") if l.strip() and not l.startswith("#")}


def day(s):
    try:
        return dt.date.fromisoformat(str(s).strip()[:10])
    except ValueError:
        return None


def next_due(tier, checked_on, empty_streak):
    """Date of a page's next check. empty_streak = how many checks in a row found no ads (this one included)."""
    if empty_streak >= 2:
        gap = NO_ADS_AGAIN_GAP
    elif empty_streak == 1:
        gap = NO_ADS_GAP
    else:
        gap = GAP[tier]
    return checked_on + dt.timedelta(days=gap)


def read_log():
    """{page_id: [log line, ...]} oldest first. An empty or missing log gives {}."""
    try:
        rows = rx({"action": "read_tab", "tab": LOG_TAB, "start": 1, "n": 100000})["rows"]
    except RuntimeError as e:
        if "tab not found" in str(e):
            return {}
        raise
    if not rows:
        return {}
    h, out = rows[0], defaultdict(list)
    for r in rows[1:]:
        line = dict(zip(h, r))
        pid = (line.get("Facebook page ID") or "").strip()
        if pid:
            out[pid].append(line)
    for pid in out:
        out[pid].sort(key=lambda x: (day(x.get("Date")) or dt.date.min))
    return out


def page_state(lines, tier, today):
    """(due, last_check, empty_streak, next_check) of one page from its log lines."""
    if not lines:
        return True, None, 0, None
    streak = 0
    for x in reversed(lines):
        if (x.get("Result note") or "").strip().lower().startswith(NO_ADS):
            streak += 1
        else:
            break
    last = day(lines[-1].get("Date"))
    nxt = day(lines[-1].get("Next check due")) or (next_due(tier, last, streak) if last else None)
    return (nxt is None or nxt <= today), last, streak, nxt


def pick(niche=None, today=None, allow_d=False, recheck_all=False):
    today = today or dt.date.today()
    shops = listed(read_rows())
    log = read_log()
    winners = OWNER_WINNERS | seed_domains()
    # a shared page belongs to the best tier among its shops
    page_tier = {}
    for d, r in shops.items():
        t = (r.get("Tier") or "").strip() or row_tier(r)
        for p in PAGE_ID.findall(r.get("Facebook page IDs") or ""):
            if p not in page_tier or TIERS.index(t) < TIERS.index(page_tier[p]):
                page_tier[p] = t
    order, no_page = [], []
    for d, r in shops.items():
        t = (r.get("Tier") or "").strip() or row_tier(r)
        if d in SKIP_SHOPS:                     # owner, 26 Nov: big stores and non-competitors stay out of flow C
            continue
        if niche and niche.lower() not in (r.get("Main niches") or "").lower():
            continue
        pages = list(dict.fromkeys(PAGE_ID.findall(r.get("Facebook page IDs") or "")))
        if not pages:
            no_page.append({"shop": d, "tier": t})
            continue
        # rule 2a (owner, 27 Nov): German-language markets first: within a tier, .de / .at / .ch shops come first
        german = 0 if d.rsplit(".", 1)[-1] in ("de", "at", "ch") else 1
        order.append((TIERS.index(t), german, 0 if d in winners else 1, -len(pages), d, t, pages))
    order.sort()
    # D waits until every A, B and C page has been checked once
    abc_unchecked = sum(1 for p, t in page_tier.items() if t in "ABC" and not log.get(p))
    queue, pulled, skipped_d, ask_owner = [], set(), 0, []
    for _, _, _, _, d, t, pages in order:
        due, shared = [], []
        for p in pages:
            ok, last, streak, nxt = page_state(log.get(p, []), page_tier[p], today)
            if streak >= 3:
                ask_owner.append(p)             # empty at its first, 30-day and 90-day checks: owner decides
            # recheck_all (owner, 2 Dec): the rules changed on 2 Dec, so pages last checked before then are searched again
            if not ok and not (recheck_all and last and last < dt.date(2026, 12, 2)):
                continue
            if p in pulled:
                shared.append(p)
            else:
                due.append(p)
        if not due and not shared:
            continue
        if t == "D" and abc_unchecked and not allow_d:   # allow_d: a hand-picked shop list (pull_ads --shops-file)
            skipped_d += 1
            continue
        pulled.update(due)
        queue.append({"shop": d, "tier": t, "winner": d in winners, "pages": due, "already_pulled": shared,
                      "pages_on_list": len(pages)})
    return {"today": today.isoformat(), "niche": niche, "queue": queue, "no_page": no_page,
            "d_waiting": skipped_d, "abc_pages_never_checked": abc_unchecked,
            "ask_owner_empty_pages": sorted(set(ask_owner)), "log_pages": len(log)}


def main():
    a = sys.argv[1:]
    niche = a[a.index("--niche") + 1] if "--niche" in a else None
    out = a[a.index("--out") + 1] if "--out" in a else None
    res = pick(niche)
    q = res["queue"]
    print(f"{res['today']}: {len(q)} shops due, {sum(len(x['pages']) for x in q):,} pages to pull"
          + (f" (only \"{niche}\")" if niche else ""))
    print("per tier (shops / pages):", {t: (sum(1 for x in q if x["tier"] == t), sum(len(x["pages"]) for x in q if x["tier"] == t))
                                         for t in TIERS})
    print(f"tier D waits: {res['d_waiting']} shops (A, B and C pages never checked: {res['abc_pages_never_checked']:,})")
    print("shops without a Facebook page ID:", ", ".join(f"{x['shop']} ({x['tier']})" for x in res["no_page"]) or "none")
    print("pages already in the activity log:", res["log_pages"])
    if res["ask_owner_empty_pages"]:
        print(f"ASK THE OWNER: {len(res['ask_owner_empty_pages'])} pages had no ads at their first, 30-day and 90-day checks (still checked until the owner decides)")
    print("\nfirst 15 shops:")
    for i, x in enumerate(q[:15], 1):
        extra = f", {len(x['already_pulled'])} already pulled" if x["already_pulled"] else ""
        print(f"{i:3}. {x['tier']} {'winner ' if x['winner'] else '       '}{x['shop']}: {len(x['pages'])} pages{extra}")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(res, indent=1))
        print("saved", out)


if __name__ == "__main__":
    main()
