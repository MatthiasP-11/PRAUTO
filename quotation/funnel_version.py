"""Find which of our ClickUp funnel versions (ADV, ADV2, PP, LIS2 ...) a relaunch row copies (owner, 2 Dec).

The relaunch row's ADV/LIS link and PP link are compared with the "Competitor ADV" and "Competitor PP" links of the
ClickUp tasks with the same SKU (data/catalogue.json, built by product_research/catalogue.py). Links are compared
without https, www, the part after ? or #, and a trailing slash.
  exact      one of our links is the same page as one of the task's competitor links
  same funnel same shop and the same funnel folder (first part of the path, e.g. /lymphora-UK/...)
  none       no task matches: the row is held back and the owner is asked
The version is the end of the task name (CHP561 - LightStep - ADV2 -> ADV2); the quotation SKU is CHP561_ADV2.
"""
import json, re
from pathlib import Path

CAT = Path(__file__).resolve().parent.parent / "data" / "catalogue.json"
VER_RE = re.compile(r"-\s*(ADV|LIS|PP)\s*(\d*)\s*$", re.I)


def norm(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://", "", u).split("#")[0].split("?")[0].rstrip("/")
    return re.sub(r"^www\.", "", u)


def folder(u):
    parts = norm(u).split("/")
    return "/".join(parts[:2]) if len(parts) > 1 else ""


def version(name):
    m = VER_RE.search((name or "").replace("™", " "))
    return (m.group(1).upper() + m.group(2)) if m else None


def match(sku, adv, pp, cat=None):
    """-> (version or None, how, task name); how is 'exact', 'same funnel', 'several' or 'none'."""
    cat = cat if cat is not None else json.loads(CAT.read_text())
    ours = [norm(x) for x in (adv, pp) if x]
    tasks = [t for t in cat if (t.get("sku") or "").upper().replace(" ", "") == sku.upper().replace(" ", "")
             and t.get("market") == "CH"]
    for how, key in (("exact", norm), ("same funnel", folder)):
        mine = {key(x) for x in (adv, pp) if x} - {""}
        hits = [t for t in tasks if mine & ({key(t.get("comp_adv")), key(t.get("comp_pp"))} - {""})]
        vers = {version(t["name"]) for t in hits} - {None}
        if len(vers) == 1:
            t = hits[0]
            return vers.pop(), how, t["name"]
        if len(vers) > 1:
            return None, "several", "; ".join(t["name"] for t in hits)
    return None, "none", "; ".join(t["name"] for t in tasks)
