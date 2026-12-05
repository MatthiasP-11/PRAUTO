"""Step 6: hard checks on the short list after the funnel pages were opened (step 5), then a table for Claude's
judgement (rules that need reading: supplements 19, sex toys and erection aids 20, season 23, too branded 21a).
Out: shops in too_branded.txt or pages showing "Health Routine" (owner, 5 Dec), funnel not online (unless Relaunch: rule 44a, our own funnel), Ad 1 funnel not Funnelish, quiz (rule 18),
1-piece price over EUR 65 (rule 16), more than 2 variant options (rule 17), already in "Ad Library Research".
Writes data/fast/judged.json and fast_research/judged.md.
    python3 fast_research/step6_judge.py
"""
import json, re
from common import DATA, ROOT, TODAY

EUR = {"EUR": 1, "GBP": 1.17, "CHF": 1.05, "USD": 0.92, "SEK": 0.088, "DKK": 0.134, "NOK": 0.085, "kr": 0.09}
S = json.loads((DATA / "shortlist.json").read_text())
F = json.loads((DATA / "funnels.json").read_text())


def name(f):
    t = f.get("order_text") or ""
    m = re.search(r"([A-Z][\w\-]{2,}(?: [A-Z][\w\-]+)?)\s?[™®]", t) or re.search(r"([A-Z][\w\-]{2,}(?: [A-Z][\w\-]+)?)\s?[™®]", f.get("adv_text") or "")
    return m.group(1) if m else ""


def price_eur(f):
    for k in ("one_piece", "cheapest"):
        v = f.get(k) or ""
        m = re.match(r"([\d.]+) (\w+)", v)
        if m and m.group(2) in EUR: return round(float(m.group(1)) * EUR[m.group(2)], 2), k
    return None, ""


BRANDED = {l.strip() for l in (ROOT / "fast_research" / "too_branded.txt").read_text().splitlines() if l.strip() and not l.startswith("#")}
out = []
for n, r in enumerate(S, 1):
    f = F.get(r["funnel"].split("#")[0], {})
    p, pk = price_eur(f)
    opts = [len(v) for v in f.get("variants", [])]
    why = []
    if r["in_tab"]: why.append("already in the tab")
    if r["competitor"] in BRANDED or f.get("health_routine"): why.append("too branded: Health Routine (owner, 5 Dec)")
    if not f.get("online"):
        if r["kind"] == "Relaunch": r["flags"].append("competitor funnel offline: only with our own CH funnel (rule 44a)")
        else: why.append("funnel not online")
    elif not f.get("funnelish"): why.append("Ad 1 funnel not Funnelish")
    if f.get("quiz"): why.append("quiz (rule 18)")
    if p and p > 65 and pk == "one_piece": why.append(f"price {p} EUR (rule 16)")
    if opts and max(opts) > 2 and max(opts) < 30: why.append(f"{max(opts)} variant options (rule 17)")
    if p and p > 65 and pk == "cheapest": r["flags"].append(f"cheapest price read {f.get('cheapest')}: check")
    out.append({**r, "n": n, "name": name(f), "price_eur": p, "price_from": pk, "variants": opts,
                "pp_link": f.get("pp_link", ""), "adv_link": f.get("adv_link", ""), "online": f.get("online"),
                "out": why, "order_text": (f.get("order_text") or "")[:400]})
(DATA / "judged.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
L = [f"# Short list checked {TODAY} (hard checks; rules that need reading are judged by Claude)\n",
     "| # | Product | Shop | Kind | Ad 1 reach | Price (EUR) | Result |", "|---|---|---|---|---|---|---|"]
for r in out:
    k = r["kind"] + (" " + r["clickup"][0]["sku"] if r["clickup"] else "")
    L.append(f"| {r['n']} | {r['name'] or r['product']} | {r['competitor']} | {k} | {r['ad1']['reach']:,} | {r['price_eur'] or '?'} | "
             f"{'out: ' + '; '.join(r['out']) if r['out'] else 'to judge' + (': ' + '; '.join(r['flags']) if r['flags'] else '')} |")
(ROOT / "fast_research" / "judged.md").write_text("\n".join(L) + "\n")
print(sum(not r["out"] for r in out), "to judge,", sum(bool(r["out"]) for r in out), "out")
