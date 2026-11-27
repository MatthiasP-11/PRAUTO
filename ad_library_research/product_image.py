"""Flow C: the product picture of a row ("Products image link", PLAN.md rule 29), chosen so it shows the product.

Why (owner, 27 Nov): the first big picture or the share picture of a funnel is often a logo, a press logo, a doctor,
a customer, a flag or a before/after shot, not the product. Long-term fix:
  1. collect every picture of the order page (and of the advertorial before it), at least 300 x 300;
  2. drop logos, badges, stars, flags, check marks, press logos and avatars (address, size and shape), and pictures
     with very few colours (icons, drawings, blank squares);
  3. rank the rest: the product name in the address or alt text, a plain background around the edges (pack shots),
     a square-ish shape, and the place on the page (the order page's gallery comes first);
  4. make one contact sheet per row (numbered tiles) so the picture is checked by eye before the row is written;
  5. the chosen picture is saved in rows.json with "_image_checked": true. write_rows.py refuses rows without it.

    python3 ad_library_research/product_image.py --run-id R            # options + contact sheets for rows.json
    python3 ad_library_research/product_image.py --run-id R --pick "<Row key>=3" ["<Row key>=1" ...]
    python3 ad_library_research/product_image.py --run-id R --keep "<Row key>"   # the current picture is fine
Contact sheets: data/ad_library/<run id>/images/<n>.jpg (n = the row's place in rows.json, from 1). Writes nothing
to the sheet. For a row already in the tab, change the picture with alr_set_fields ("Products image link"; the
receiver also updates the Image cell).
"""
import asyncio, io, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHROMIUM = "/opt/pw-browsers/chromium"
UA = {"User-Agent": "Mozilla/5.0"}
SKIP = re.compile(r"logo|icon|favicon|trustpilot|star|rating|badge|seal|flag|check|tick|verified|avatar|profile|"
                  r"author|review|payment|visa|mastercard|paypal|klarna|guarantee|garant|shipping|delivery|arrow|"
                  r"emoji|sprite|banner-press|as-seen|press|media-logo|tv-logo", re.I)
SIZE_HINT = re.compile(r"([?&](w|width|h|height)=\d+)", re.I)

JS_IMAGES = """()=>[...document.images].map((e,i)=>({src:e.currentSrc||e.src,w:e.naturalWidth,h:e.naturalHeight,
  alt:(e.alt||'')+' '+(e.title||''),y:Math.round(e.getBoundingClientRect().top+window.scrollY),i}))"""


async def page_images(pg):
    """Every picture of the open page, after scrolling so lazy pictures load."""
    for _ in range(8):
        await pg.mouse.wheel(0, 1600); await pg.wait_for_timeout(300)
    await pg.wait_for_timeout(800)
    return await pg.evaluate(JS_IMAGES)


def clean(src):
    return SIZE_HINT.sub("", src).rstrip("?&") if "img.funnelish.com" in src else src


def candidates(images, name="", page=0):
    """Pictures that can be a product picture, with a first score (without looking at the pixels)."""
    words = [w for w in re.findall(r"[a-zà-ÿ]{4,}", (name or "").split("(")[0].lower())]
    out, seen = [], set()
    for im in images:
        src = clean(im.get("src") or "")
        w, h = im.get("w") or 0, im.get("h") or 0
        if not src.startswith("http") or src in seen or src.lower().endswith(".svg"):
            continue
        seen.add(src)
        if w < 300 or h < 300 or not 0.6 <= w / h <= 1.7 or SKIP.search(src + " " + (im.get("alt") or "")):
            continue
        s = 0.0
        hay = (src + " " + (im.get("alt") or "")).lower()
        if any(x in hay for x in words):
            s += 3
        s += max(0, 2 - im.get("i", 0) / 10)            # earlier on the page
        s += 1 if page == 1 else 0                      # the order page's gallery beats the advertorial
        out.append({"src": src, "w": w, "h": h, "score": s})
    return out


def fetch(src, size=320):
    from PIL import Image
    data = urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=20).read()
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGBA").convert("RGB") if im.mode in ("P", "LA", "RGBA") else im.convert("RGB")
    im.thumbnail((size, size))
    return im


def plain_edges(im):
    """0..1: how plain the border of the picture is (pack shots sit on a plain background)."""
    g = im.convert("L").resize((48, 48))
    px = g.load()
    edge = [px[x, y] for x in range(48) for y in (0, 1, 46, 47)] + [px[x, y] for y in range(48) for x in (0, 1, 46, 47)]
    m = sum(edge) / len(edge)
    sd = (sum((v - m) ** 2 for v in edge) / len(edge)) ** 0.5
    return max(0.0, 1 - sd / 40)


def colours(im):
    """How many colours cover at least 0.5% of the picture each. Icons, check marks, menu buttons and blank
    squares have very few (under 20); photos and pack shots have many."""
    q = im.resize((64, 64)).quantize(colors=64)
    return sum(1 for n, _ in q.getcolors() or [] if n >= 0.005 * 64 * 64)


def rank(cands, limit=12):
    """Adds the pixel check, removes pictures that can't be opened, best first."""
    out = []
    for c in cands:
        try:
            im = fetch(c["src"])
        except Exception:
            continue
        if colours(im) < 20:                            # an icon, a drawing or a blank square
            continue
        c = {**c, "score": round(c["score"] + 2 * plain_edges(im), 2)}
        c["_im"] = im
        out.append(c)
    out.sort(key=lambda c: -c["score"])
    return out[:limit]


def contact_sheet(options, path, current=""):
    from PIL import Image, ImageDraw
    tiles = []
    for n, c in enumerate(options):
        t = Image.new("RGB", (330, 350), "white")
        t.paste(c["_im"], (5, 25))
        mark = "  (now)" if c["src"] == current else ""
        ImageDraw.Draw(t).text((5, 5), f"{n}  score {c['score']}{mark}", fill="red")
        tiles.append(t)
    if not tiles:
        return False
    cols = 4
    sheet = Image.new("RGB", (330 * cols, 350 * ((len(tiles) + cols - 1) // cols)), "white")
    for n, t in enumerate(tiles):
        sheet.paste(t, ((n % cols) * 330, (n // cols) * 350))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=75)
    return True


async def options_for(urls, name):
    """Picture options from the row's pages: the advertorial (page 0) and the order page (page 1)."""
    from playwright.async_api import async_playwright
    cands = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROMIUM)
        for page, u in enumerate(urls):
            if not u:
                continue
            pg = await b.new_page(viewport={"width": 1280, "height": 900})
            try:
                await pg.goto(u, timeout=45000); await pg.wait_for_timeout(2500)
                cands += candidates(await page_images(pg), name, page)
            except Exception as e:
                print(f"    could not open {u}: {e}", flush=True)
            await pg.close()
        await b.close()
    best = {}
    for c in cands:                                     # the same picture on both pages: keep the higher score
        if c["src"] not in best or c["score"] > best[c["src"]]["score"]:
            best[c["src"]] = c
    return rank(list(best.values()))


def main():
    a = sys.argv[1:]
    run_id = a[a.index("--run-id") + 1] if "--run-id" in a else sys.exit(__doc__)
    d = ROOT / "data" / "ad_library" / run_id
    rows = json.loads((d / "rows.json").read_text())
    by_key = {r["Row key"]: r for r in rows}
    if "--pick" in a or "--keep" in a:
        for arg in a[a.index("--pick") + 1:] if "--pick" in a else []:
            if arg.startswith("--"):
                break
            key, n = arg.rsplit("=", 1)
            r = by_key[key]
            r["Products image link"] = r["_image_options"][int(n)]
            r["_image_checked"] = True
            print(f"  {key}: picture {n}")
        for arg in a[a.index("--keep") + 1:] if "--keep" in a else []:
            if arg.startswith("--"):
                break
            by_key[arg]["_image_checked"] = True
            print(f"  {arg}: current picture kept")
    else:
        for n, r in enumerate(rows, 1):
            urls = [r.get("ADV/LIS link", ""), r.get("PP link", "")]
            print(f"{n}. {r.get('Product name', '?')}", flush=True)
            opts = asyncio.run(options_for(urls, r.get("Product name", "")))
            r["_image_options"] = [c["src"] for c in opts]
            r["_image_checked"] = False
            if opts and not r.get("Products image link"):
                r["Products image link"] = opts[0]["src"]
            ok = contact_sheet(opts, d / "images" / f"{n}.jpg", r.get("Products image link", ""))
            print(f"    {len(opts)} options" + (f", sheet images/{n}.jpg" if ok else ", no usable picture"), flush=True)
        print("Look at each sheet, then: --pick \"<Row key>=<number>\" (or --keep \"<Row key>\").")
    (d / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
