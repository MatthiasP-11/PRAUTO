"""Fills the picture fingerprint cache (ad_library_research/creatives.py) for all ads >= 12k with an Adheart preview,
16 downloads at a time, so step 4b doesn't wait for one picture after another.
    python3 fast_research/prefetch_pictures.py
"""
import concurrent.futures as cf, sys
from common import ROOT, load_memory
sys.path[:0] = [str(ROOT / "ad_library_research")]
import creatives as C

mem = load_memory()["ads"]
c = C.load()
todo = [(i, x["preview"]) for i, x in mem.items() if x["reach"] >= 12000 and x.get("preview") and not c.get(i)]
print(len(c), "in cache,", len(todo), "to fetch", flush=True)
with cf.ThreadPoolExecutor(16) as ex:
    for n, (i, h) in enumerate(zip([t[0] for t in todo], ex.map(lambda t: C.from_url(t[1]), todo)), 1):
        if h is not None: c[i] = format(h, "x")
        if n % 1000 == 0: C.save(c); print(n, flush=True)
C.save(c)
print("done", len(c))
