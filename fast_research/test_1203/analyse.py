"""Test step 3: do Adheart's free signals (days running, copies) pick the ads Meta says have high reach?"""
import json, math, collections
pool = {x["metaAdId"]: x for x in json.load(open('data/adtest/pool.json'))}
truth = json.load(open('data/adtest/meta_truth.json'))
pages = set(json.load(open('data/adtest/test_pages.json')))

ads = []
for i, t in truth.items():
    if t["start"] < "2026-06-01": continue
    x = pool.get(i)
    days = x["activity"].get("activeDays", 0) if x else None
    copies = (x.get("collation") or {}).get("count", 1) if x else None
    ads.append({"id": i, "reach": t["reach"], "page": t["page"], "inA": x is not None, "days": days, "copies": copies,
                "live": x and x["activity"].get("status") == "ACTIVE",
                "ctry": len((x or {}).get("placement", {}).get("countries", []))})
n = len(ads); big = [a for a in ads if a["reach"] >= 12000]; huge = [a for a in ads if a["reach"] >= 20000]
print(f"Meta ads on the 40 test pages since 1 June: {n}; reach >= 12k: {len(big)}; >= 20k: {len(huge)}")
print(f"of the >=12k ads, Adheart has {sum(a['inA'] for a in big)}; of all ads, {sum(a['inA'] for a in ads)}")

A = [a for a in ads if a["inA"]]
bigA = [a for a in A if a["reach"] >= 12000]
print("\nKeep only ads with at least D days running (Adheart):")
print(" D | ads kept | share of all | >=12k ads kept | share of >=12k")
for D in (0, 3, 5, 7, 10, 14, 21, 30):
    k = [a for a in A if a["days"] >= D]; kb = [a for a in k if a["reach"] >= 12000]
    print(f"{D:2} | {len(k):6} | {len(k)/len(A):5.0%} | {len(kb):5} | {len(kb)/max(1,len(bigA)):5.0%}")

print("\nKeep only ads with at least C copies:")
for C in (1, 2, 3, 5, 10):
    k = [a for a in A if a["copies"] >= C]; kb = [a for a in k if a["reach"] >= 12000]
    print(f"{C:2} | {len(k):6} | {len(k)/len(A):5.0%} | {len(kb):5} | {len(kb)/max(1,len(bigA)):5.0%}")

def score(a): return a["days"] * (1 + math.log(a["copies"] or 1))
print("\nRank by days x copies, keep the top share:")
R = sorted(A, key=score, reverse=True)
for s in (0.05, 0.1, 0.2, 0.3, 0.5):
    k = R[:int(len(R) * s)]; kb = [a for a in k if a["reach"] >= 12000]
    print(f"top {s:4.0%} ({len(k):5} ads) -> {len(kb)/max(1,len(bigA)):5.0%} of the >=12k ads")

# Ad 1: is each page's highest-reach ad among its top 5 by the free signal?
byp = collections.defaultdict(list)
for a in A: byp[a["page"]].append(a)
hit = tot = 0
for p, L in byp.items():
    best = max(L, key=lambda a: a["reach"])
    if best["reach"] < 20000: continue
    tot += 1; hit += best in sorted(L, key=score, reverse=True)[:5]
print(f"\nPages whose top ad (>=20k) is in the page's top 5 by the free signal: {hit} of {tot}")
json.dump(ads, open('data/adtest/joined.json', 'w'))
