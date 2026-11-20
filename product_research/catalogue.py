"""Build the catalogue of our own funnels from ClickUp (ZA Space + CH Space lists).

Reads every parent task (open and closed) through the ClickUp REST API with the token in the
macOS keychain (service CLICKUP_TOKEN) and writes data/catalogue.json: one entry per task with the
SKU, market, product name, funnel type, status, category, our own links, the competitor links and
the ad links already used for it (FB/Spy Advertisement Links).

Usage: python3 catalogue.py            (exit 1 with a message when the token or the API fails)
"""
from keys import secret
import json, re, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path

LISTS = {"ZA": "901510271908", "CH": "901521927420"}
FIELDS = {
    "ADV link": "own_adv", "PP (Product Page) link": "own_pp",
    "Competitor ADV": "comp_adv", "Competitor PP": "comp_pp",
    "FB/Spy Advertisement Links": "spy_links", "Product Category": "category",
    "Relaunch Tracker": "relaunch_tracker", "Type of FUNNEL": "funnel_kind",
}
NAME_RE = re.compile(r"^\s*(?:[A-Z]{1,3}\s*-\s*)?([A-Z]{2,4}P\d{2,5})\s*-\s*(.+?)\s*(?:-\s*(ADV|LIS|PP)\s*(\d*)\b.*)?$", re.I)
OUT = Path(__file__).resolve().parent.parent / "data" / "catalogue.json"


def token():
    return secret("CLICKUP_TOKEN")


def get(url, tok, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Authorization": tok})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:
                time.sleep(15 * (i + 1)); continue
            sys.exit(f"ClickUp API error {e.code}: {e.read()[:200]!r}")
        except urllib.error.URLError as e:
            if i < tries - 1:
                time.sleep(5); continue
            sys.exit(f"ClickUp API unreachable: {e}")


def field_value(f):
    v = f.get("value")
    if v is None:
        return None
    if f["type"] == "drop_down":
        for o in f.get("type_config", {}).get("options", []):
            if o.get("orderindex") == v or o.get("id") == v:
                return o.get("name")
        return None
    return v


def parse(task, market):
    name = task["name"].strip()
    sku = re.search(r"([A-Z]{2,4}P\d{2,5})", name, re.I)
    ftype = re.search(r"(?:^|[\s_-])(ADV|LIS|PP)\d*(?=$|[\s_-])", name, re.I)
    parts = [p.strip() for p in re.split(r"\s+-\s+", name)]
    prod = next((p for p in parts if "™" in p), None)
    if prod is None:  # e.g. "BHP129_ADV_AGG_NEW1 - FirmEssence": the part that is neither initials, SKU nor type
        rest = [p for p in parts if not re.fullmatch(r"[A-Z]{1,3}|.*[A-Z]{2,4}P\d{2,5}.*|(ADV|LIS|PP)\d*.*", p, re.I)]
        prod = rest[0] if rest else None
    e = {"task_id": task["id"], "market": market, "name": name,
         "status": task["status"]["status"], "url": task["url"],
         "sku": sku.group(1).upper() if sku else None,
         "product": prod.replace("™", "").strip() if prod else None,
         "funnel_type": ftype.group(1).upper() if ftype else None}
    for f in task.get("custom_fields", []):
        if f["name"] in FIELDS:
            e[FIELDS[f["name"]]] = field_value(f)
    e["used_fb_ids"] = sorted(set(re.findall(r"ads/library/\?(?:[^\s\"]*&)?id=(\d+)", e.get("spy_links") or "")))
    e["used_afterlib"] = sorted(set(re.findall(r"afterlib\.com/sharableAd\?ad_id=([0-9a-f-]+)", e.get("spy_links") or "")))
    e.pop("spy_links", None)
    return e


def main():
    tok = token()
    out = []
    for market, list_id in LISTS.items():
        page = 0
        while True:
            d = get(f"https://api.clickup.com/api/v2/list/{list_id}/task?page={page}&subtasks=false&include_closed=true&archived=false", tok)
            out += [parse(t, market) for t in d.get("tasks", [])]
            if d.get("last_page", True) or not d.get("tasks"):
                break
            page += 1
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0))
    by = {m: sum(1 for e in out if e["market"] == m) for m in LISTS}
    print(json.dumps({"tasks": len(out), **by,
                      "with_sku": sum(1 for e in out if e["sku"]),
                      "own_link": sum(1 for e in out if e.get("own_adv") or e.get("own_pp")),
                      "used_fb_ids": sum(len(e["used_fb_ids"]) for e in out),
                      "used_afterlib": sum(len(e["used_afterlib"]) for e in out)}))


if __name__ == "__main__":
    main()
