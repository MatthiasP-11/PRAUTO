"""Rule 27 check before rows are written (owner, 24 Nov, with two screenshots).

Every Meta link in the rows is opened on the public Ad Library page, one at a time and slowly. The Meta link stays for
every ad that still shows there, active or inactive. The ad gets its Adheart link (https://adheart.me/en/ads/s_<Meta ad ID>)
ONLY in the owner's two cases:
  taken_down      the ad shows, but its content is replaced by "This ad was run by an account or Page we later
                  disabled for not following our Advertising Standards" (or "This content was removed ...")
  not_in_library  the page says "Ad isn't in the Ad Library"
When the page can't be checked (Facebook holds back the cloud's requests, a timeout, nothing clear on the page), the
ad keeps its Meta link and is listed as "not checked" (the Match note of its row says so). An ad in one of the two
cases that Adheart doesn't know is reported and left out.

Reads data/ad_library/<run id>/rows.json and checked.jsonl and rewrites the ad links in rows.json. Writes nothing to
the sheet; with --sheet it also sends the corrected ads of rows already in the tab (alr_set_ads; Approved and Feedback
are never touched).
    python3 ad_library_research/verify_links.py --run-id C-2026-11-24-1 [--sheet]
"""
import asyncio, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "ad_library_research"), str(ROOT / "competitor_list")]
from check_ads import CHROMIUM, ADHEART_AD             # noqa: E402

META = re.compile(r"facebook\.com/ads/library/\?id=(\d+)")


GONE = re.compile(r"account or Page we later disabled|content was removed because it didn.t follow", re.I)
MISSING = re.compile(r"Ad isn.t in the Ad Library", re.I)


async def shows(ids):
    """{ad id: "shown" | "taken_down" | "not_in_library" | "not_checked"} from the public Ad Library page."""
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        ctx = await b.new_context(locale="en-GB")
        for i in ids:                                    # one at a time: Facebook holds back parallel pages
            pg = await ctx.new_page()
            t, state = "", "not_checked"
            try:
                await pg.goto(f"https://www.facebook.com/ads/library/?id={i}", wait_until="domcontentloaded", timeout=60000)
                for _ in range(10):                      # up to ~15 s for the ad window to appear
                    await pg.wait_for_timeout(1500)
                    t = await pg.inner_text("body")
                    if MISSING.search(t) or GONE.search(t) or re.search(r"Library ID:\s*" + i, t):
                        break
                if MISSING.search(t):
                    state = "not_in_library"
                elif GONE.search(t):
                    state = "taken_down"
                elif re.search(r"Library ID:\s*" + i, t):   # the space after ":" is often a special one
                    state = "shown"
            except Exception:
                pass
            finally:
                await pg.close()
            out[i] = state
            await asyncio.sleep(4)
        await b.close()
    return out


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    rows = json.loads((d / "rows.json").read_text())
    known = {}
    for line in open(d / "checked.jsonl"):
        x = json.loads(line)
        known[x["ad_id"]] = x.get("in_adheart", False)
    ids = sorted({m.group(1) for r in rows for ad in r["ads"] for m in [META.search(ad.get("link", ""))] if m})
    print(f"{run_id}: {len(ids)} Meta links to open", flush=True)
    # removed_by_meta comes from Meta's own data (text replaced): taken down without opening the page
    gone = set()
    for line in open(d / "checked.jsonl"):
        x = json.loads(line)
        if x.get("removed_by_meta"):
            gone.add(x["ad_id"])
    state = {i: "taken_down" for i in ids if i in gone}
    state.update(asyncio.run(shows([i for i in ids if i not in gone])) if len(state) < len(ids) else {})
    # safeguard (24 Nov): when Facebook holds the cloud back, it answers "Ad isn't in the Ad Library" even for ads
    # that run right now. A running ad (Meta's own data, no stop date) is always in the library: such an answer
    # means the page couldn't be checked. When most answers are "not in the library", none of them is trusted.
    running = {}
    for line in open(d / "checked.jsonl"):
        x = json.loads(line); running[x["ad_id"]] = bool(x.get("live"))
    for i in list(state):
        if state[i] == "not_in_library" and running.get(i):
            state[i] = "not_checked"
    opened = [i for i in ids if i not in gone]
    if opened and sum(state.get(i) == "not_in_library" for i in opened) > len(opened) / 2:
        print("WARNING: most pages say 'not in the Ad Library': Facebook is probably holding the cloud back; none trusted")
        for i in opened:
            if state.get(i) == "not_in_library":
                state[i] = "not_checked"
    swapped, lost, unchecked = 0, [], []
    for r in rows:
        keep = []
        for ad in r["ads"]:
            m = META.search(ad.get("link", ""))
            s = state.get(m.group(1)) if m else None
            if s in ("taken_down", "not_in_library"):
                if known.get(m.group(1)):
                    ad["link"] = ADHEART_AD + m.group(1); swapped += 1
                else:
                    lost.append((r["Product name"], m.group(1), s)); continue
            elif s == "not_checked":
                unchecked.append((r["Product name"], m.group(1)))
                note = r.get("Match note", "")
                if "link not checked" not in note:
                    r["Match note"] = (note + " " if note else "") + "Meta link not checked (Facebook held back the page)."
            keep.append(ad)
        r["ads"] = keep
    (d / "rows.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    from collections import Counter
    print(f"{len(ids)} Meta links: {dict(Counter(state.values()))}; swapped to Adheart: {swapped}; "
          f"not in Adheart, left out: {len(lost)}; kept but not checked: {len(unchecked)}")
    for name, i, s in lost:
        print("  left out:", name, i, s)
    for name, i in unchecked:
        print("  not checked:", name, i)
    short = [(r["Product name"], len(r["ads"])) for r in rows if len(r["ads"]) < 5]
    if short:
        print("rows now under 5 ads (rule 8):", short)
    if "--sheet" in a:
        from rx import rx
        print(rx({"action": "alr_set_ads", "rows": [{"Row key": r["Row key"], "ads": r["ads"]} for r in rows]}))


if __name__ == "__main__":
    main()
