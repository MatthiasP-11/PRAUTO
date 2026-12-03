"""Shared bits of the fast research test version: paths, the memory file, the step log.

Memory (data/fast/memory.json): every ad Meta told us about with at least KEEP reach, plus per page the day it was
last asked. A copy is saved to fast_research/memory/ (gzip) so a wiped computer loses nothing.
Step log (data/fast/steps.log and fast_research/runs.md): how long each step took and Meta's usage, so the owner
can see good-day and bad-day times.
"""
import datetime as dt, gzip, json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "fast"; DATA.mkdir(parents=True, exist_ok=True)
SAVED = ROOT / "fast_research" / "memory"; SAVED.mkdir(parents=True, exist_ok=True)
sys.path[:0] = [str(ROOT / "product_research"), str(ROOT / "competitor_list"), str(ROOT / "ad_library_research")]

KEEP = 5000                      # ads below this reach are not kept in the memory (never useful as Ad 1-6)
LOOKBACK = 150                   # days of ads asked from Meta (Ad 1 window is 90 days; ads 2-6 may be older)
TODAY = dt.date.today()


def load_memory():
    f = DATA / (__import__("os").environ.get("FAST_MEM") or "memory.json")
    if not f.exists() and (SAVED / "memory.json.gz").exists():
        f.write_bytes(gzip.decompress((SAVED / "memory.json.gz").read_bytes()))
    return json.loads(f.read_text()) if f.exists() else {"ads": {}, "pages": {}}


def save_memory(mem):
    raw = json.dumps(mem, ensure_ascii=False, separators=(",", ":")).encode()
    (DATA / "memory.json").write_bytes(raw)
    (SAVED / "memory.json.gz").write_bytes(gzip.compress(raw))


class Step:
    """with Step("name") as s: ... ; s.note("..."). Logs time and Meta's highest usage."""
    def __init__(self, name): self.name, self.notes = name, []
    def note(self, t): self.notes.append(t); print(" ", t, flush=True)
    def __enter__(self): self.t = time.time(); print(f"== {self.name}", flush=True); return self
    def __exit__(self, *e):
        try:
            import meta_search as m; st = m.stats
        except Exception:
            st = {}
        line = (f"{dt.datetime.now():%Y-%m-%d %H:%M} | {self.name} | {round(time.time() - self.t)} s | "
                f"Meta questions {st.get('lookups', 0)}, highest usage {st.get('max_usage_pct', 0)}%, "
                f"paused {st.get('paused_seconds', 0)} s | " + "; ".join(self.notes))
        print(line, flush=True)
        with open(DATA / "steps.log", "a") as f: f.write(line + "\n")
        with open(ROOT / "fast_research" / "runs.md", "a") as f: f.write("- " + line + "\n")
