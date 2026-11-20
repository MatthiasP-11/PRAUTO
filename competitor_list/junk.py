"""Random-looking addresses (e.g. fm6zf7ar1nm.com, 3vm107.com, trycloud9tracking.com): throwaway ad, redirect or
tracking domains, not real stores. The owner wants them out of the competitor list (2026-11-20), unless
Funnelish is proven on them."""
import re
NOT_SHOPS = {"clickbank.net"}   # owner (2026-11-20): affiliate network, not a competitor shop
KEEP = {"im8health.com", "8thwndr.com", "shop2cen.com", "care4vitality.com", "wwwgold24.com", "mirevastore365.com"}
TRACK = re.compile(r"tracking|^trk|trk$|cloud9")   # whole tracker words only ("teethcaredirect" is a real shop)

def is_junk(d):
    d = d.lower().strip()
    if d in NOT_SHOPS: return True
    if d in KEEP: return False
    lab = d.split(".")[0]
    if TRACK.search(lab): return True
    return bool(re.search(r"\d[a-z]", lab)) or (bool(re.search(r"\d", lab)) and not re.search(r"[aeiou][^aeiou\d]*[aeiou]", lab))
