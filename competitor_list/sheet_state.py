"""What the competitor list already knows, rebuilt from the sheet and the repo, so a new cloud session can carry on.

Earlier runs kept this in data/competitors/ (proven_domains.json, proven_other.json, *_state*.json), which only
lives in the session that made it. Now:
  - the shops already in the "Funnelish Competitors" tab, their "Other stores" and "Proven competitor" come from
    the sheet itself (read_tab);
  - the proven competitors are the domains in product_research/docs/winning_funnels_seed.csv, every shop the
    sheet marks "Proven competitor", and every "Other stores" shop of those, several links deep (same competitor);
  - shops checked but left out of the tab (not Funnelish, no ads, random-looking address) are in
    competitor_list/not_listed.jsonl, which IS committed. bulk_competitors.py adds a line for each one.
Old data/competitors/ files are still read when they exist (an older session's container), never needed.
"""
import csv, datetime as dt, glob, json, os
from pathlib import Path

from rx import rx

HERE = Path(__file__).resolve().parent
SEED = HERE.parent / "product_research" / "docs" / "winning_funnels_seed.csv"
NOT_LISTED = HERE / "not_listed.jsonl"
C = Path("data/competitors")
TAB = "Funnelish Competitors"
OTHER = "Other stores (same competitor)"


def first(cell):
    """read_tab adds a cell's hidden links to its text ("iselle.net http://iselle.net"): keep the domain only."""
    return (cell or "").strip().split()[0].lower() if (cell or "").strip() else ""


def read_rows():
    return rx({"action": "read_tab", "tab": TAB, "start": 1, "n": 5000})["rows"]


def listed(rows):
    """{domain: {column: value}} for every row of the tab."""
    h = rows[0]
    return {first(r[0]): dict(zip(h, r)) for r in rows[1:] if r and first(r[0])}


def other_stores(row):
    return {first(x) for x in (row.get(OTHER) or "").split(",") if first(x)}


def seed_domains():
    out = set()
    for r in csv.DictReader(open(SEED)):
        d = (r.get("competitor_domain") or "").strip().lower()
        if "." in d and " " not in d: out.add(d)
    return out


def _old_json(name):
    p = C / name
    return set(json.load(open(p))) if p.exists() else set()


def proven_sets(rows):
    """(core, other): core = seed list + shops the sheet marks proven (+ an old proven_domains.json);
    other = every shop reached from core through "Other stores" links, not in core."""
    L = listed(rows)
    core = seed_domains() | _old_json("proven_domains.json") | \
        {d for d, r in L.items() if (r.get("Proven competitor") or "").strip() == "Proven competitor"}
    P, grow = set(core) | _old_json("proven_other.json"), True
    while grow:
        new = {x for d in P if d in L for x in other_stores(L[d])} - P
        grow = bool(new); P |= new
    return core, P - core


def not_listed():
    """{domain: reason} for shops checked and left out of the tab (committed record + old state files)."""
    out = {}
    for f in glob.glob(str(C / "*state*.json")):
        try:
            for d, v in json.load(open(f))["done"].items():
                if str(v).startswith("not listed") or v == "no ads": out[d] = v
        except Exception:
            pass
    if NOT_LISTED.exists():
        for line in open(NOT_LISTED):
            try:
                e = json.loads(line); out[e["domain"]] = e["reason"]
            except Exception:
                pass
    return out


def note_not_listed(domain, reason):
    """Adds one line to not_listed.jsonl. One short write per line, so the 3 parallel parts can share the file."""
    line = json.dumps({"domain": domain, "reason": reason, "date": dt.date.today().isoformat()}) + "\n"
    fd = os.open(NOT_LISTED, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try: os.write(fd, line.encode())
    finally: os.close(fd)


def checked(rows):
    """Every shop already handled: in the tab, in not_listed.jsonl, or in an old state file."""
    done = set(listed(rows)) | set(not_listed())
    for f in glob.glob(str(C / "*state*.json")):
        try: done |= set(json.load(open(f))["done"])
        except Exception: pass
    return done


if __name__ == "__main__":   # python3 competitor_list/sheet_state.py   -> a summary, writes nothing
    rows = read_rows(); L = listed(rows); core, other = proven_sets(rows)
    nl = not_listed()
    follow = {x for r in L.values() for x in other_stores(r)} - set(L) - set(nl)
    print(f"rows {len(L)}; proven core {len(core)} (seed {len(seed_domains())}), proven other {len(other)}; "
          f"not listed {len(nl)}; other stores not yet checked {len(follow)}")
