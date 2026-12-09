"""Find which of our ClickUp funnel versions (ADV, ADV2, PP, LIS2 ...) a relaunch row copies (owner, 2 Dec).

The relaunch row's ADV/LIS link and PP link are compared with the "Competitor ADV" and "Competitor PP" links of the
ClickUp tasks with the same SKU (data/catalogue.json, built by product_research/catalogue.py). Links are compared
without https, www, the part after ? or #, and a trailing slash.
  exact      one of our links is the same page as one of the task's competitor links
  same funnel same shop and the same funnel folder (first part of the path, e.g. /lymphora-UK/...)
  same product  the product name (from our links, or the first word of the row's Product name) is in the task's
                competitor link; when several versions have it, the one from the same shop wins (owner, 3 Dec)
  none       no task matches, or still several versions: the row is held back and the owner is asked
The version is the end of the task name (CHP561 - LightStep - ADV2 -> ADV2); the quotation SKU is CHP561_ADV2.
"""
import json, re
from pathlib import Path

CAT = Path(__file__).resolve().parent.parent / "data" / "catalogue.json"
VER_RE = re.compile(r"-\s*(ADV|LIS|PP)\s*(\d*)\s*(?=-|$)", re.I)  # also "CHP669 - ScratchGuard - PP - VT" (a tag after the version)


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


GENERIC = {"advertorial", "lander", "landing", "salepage", "salespage", "checkout", "products", "product", "pages",
           "sales", "offer", "order", "index", "shop", "store", "angebot", "seite", "article", "health", "wellness",
           "journal", "magazine", "magazin", "landingpage", "device", "research", "blog", "news", "special"}


def words(*texts):
    out = set()
    for t in texts:
        path = "/".join(norm(t).split("/")[1:]) if "/" in norm(t) or "." in (t or "") else (t or "").lower()
        for w in re.findall(r"[a-zäöüé]{5,}", path):
            if w not in GENERIC:
                out.add(w)
    return out


def match(sku, adv, pp, cat=None, name=""):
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
    mine = words(adv, pp)
    first = re.findall(r"[a-zäöüé]{4,}", (name or "").lower())
    if first:
        mine.add(first[0])
    shops = {norm(x).split("/")[0] for x in (adv, pp) if x}
    def tokens(t):  # whole words of the task's competitor links (venara, bellavren, lumovio ...)
        return set(re.findall(r"[a-zäöüé]+", norm(t.get("comp_adv")) + " " + norm(t.get("comp_pp"))))
    hits = [t for t in tasks if mine & tokens(t)]
    vers = {version(t["name"]) for t in hits} - {None}
    if len(vers) > 1:
        same = [t for t in hits if shops & {norm(t.get("comp_adv")).split("/")[0], norm(t.get("comp_pp")).split("/")[0]} - {""}]
        if {version(t["name"]) for t in same} - {None}:
            hits, vers = same, {version(t["name"]) for t in same} - {None}
    if len(vers) == 1:
        return vers.pop(), "same product", hits[0]["name"]
    if len(vers) > 1:
        return None, "several", "; ".join(t["name"] for t in hits)
    return None, "none", "; ".join(t["name"] for t in tasks)
