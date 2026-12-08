"""Flow D: copy approved rows of "Ad Library Research" to the "Prod research_OFFIC_CH" tab (quotation sheet).

    python3 quotation/move_rows.py            # dry run: shows what would go where, writes nothing
    python3 quotation/move_rows.py --write    # writes through comp_receiver.gs (q_write) and ticks "Moved to quotation sheet"

Rules (owner, 27 Nov; quotation/PLAN.md): only rows with Approved ticked and "Moved to quotation sheet" not ticked,
not ZA-only. Each row goes into the next waiting CH row after the last row with Category / Brand Name / links.
B Category from quotation/categories.json (the tab's own drop-down; "Others" when nothing fits), C SKU only for
relaunches (our SKU from column F plus our ClickUp funnel version, e.g. CHP561_ADV2; quotation/funnel_version.py), M Brand Name "relaunch" or "new product", O ADV/LIS link, P PP link,
Q the Ad 1-6 links one per line. Nothing else is touched.
A row with a problem (no category, relaunch without SKU) is held back and reported; the others are written.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "competitor_list"))
from rx import rx
from funnel_version import match, CAT
import subprocess

CATS = json.loads((ROOT / "quotation" / "categories.json").read_text())


def plan():
    if not CAT.exists():  # the ClickUp catalogue lives in data/, which is lost with each cloud computer
        subprocess.run([sys.executable, str(ROOT / "product_research" / "catalogue.py")], check=True)
    rows = rx({"action": "alr_rows"})["rows"]
    q = rx({"action": "q_inspect", "n": 200})
    options = next(iter(q["category_lists"].values())) or []
    todo = [r for r in rows if r["Approved"] and str(r.get("Moved to quotation sheet")).upper() != "TRUE"
            and r.get("Market(s)", "").strip() != "ZA"]
    free = q["next_rows"]
    out, problems = [], []
    for r in todo:
        relaunch = r["Kind"] == "Relaunch"
        cat = CATS.get(r["Row key"])
        bad = []
        if cat not in options:
            bad.append(f"row {r['_row']}: no category chosen (or not in the list): {cat}")
        if relaunch and not r["SKU"]:
            bad.append(f"row {r['_row']}: relaunch without SKU in column F")
        sku = ""
        given = re.search(r"_(ADV|LIS|PP)\d*$", r["SKU"].strip(), re.I) if relaunch else None
        if given:  # the owner already wrote the version in column F (e.g. CHP582_ADV): used as it is
            sku = r["SKU"].strip().replace(" ", "")
        elif relaunch and r["SKU"]:  # owner, 2-3 Dec: SKU with our ClickUp funnel version, e.g. CHP561_ADV2
            ver, how, names = match(r["SKU"], r.get("ADV/LIS link", ""), r.get("PP link", ""), name=r.get("Product name", ""))
            if ver:
                sku = f"{r['SKU'].replace(' ', '')}_{ver}"
            else:
                bad.append(f"row {r['_row']}: no ClickUp funnel version matches ({how}): {names}")
        if bad:  # held back; the rows after it move up
            problems += bad
            continue
        n = len(out)
        ads = [r.get(f"Ad {i}", "").strip() for i in range(1, 7)]
        out.append({"Row key": r["Row key"], "_research_row": r["_row"], "_feedback": r.get("Feedback", ""),
                    "_name": r.get("Product name", ""), "_kind": r["Kind"],
                    "row": free[n]["row"], "_sku_there": free[n]["sku"],
                    "category": cat, "sku": sku,
                    "brand": "relaunch" if relaunch else "new product",
                    "adv": r.get("ADV/LIS link", "").strip(), "pp": r.get("PP link", "").strip(),
                    "fb": "\n".join(a for a in ads if a)})
    return q, options, out, problems


def main():
    q, options, out, problems = plan()
    print(f"CH tab: last filled row {q['last_filled_row']}; {len(out)} rows to move")
    for o in out:
        print(f"\nresearch row {o['_research_row']} ({o['_kind']}, {o['_name'] or 'no name'}) -> CH row {o['row']}")
        print(f"  B {o['category']} | C {o['sku'] or '(stays ' + o['_sku_there'] + ')'} | M {o['brand']}")
        print(f"  O {o['adv'] or '(empty)'}\n  P {o['pp']}\n  Q {len(o['fb'].splitlines())} ad links")
    for p in problems:
        print("PROBLEM:", p)
    if "--write" not in sys.argv:
        print("\nDry run: nothing written.")
        return
    if problems:
        print("The rows with a problem are held back; the others are written.")
    send = [{k: v for k, v in o.items() if not k.startswith("_")} for o in out]
    res = rx({"action": "q_write", "rows": send})
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
