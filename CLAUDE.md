# PRAUTO: instructions for Claude sessions

PRAUTO is the repo and project name. It holds two automations: **flow A, "Product Research"** (`product_research/`) and **flow B, "Funnelish Competitors"** (`competitor_list/`). Never call flow A "Auto PR" (too close to PRAUTO); only the sheet tab, `auto_pr_receiver.gs` and the `AUTO_PR_` secrets still carry that name until they are renamed together. `README.md` explains both; each folder has its own README.

## Rules for every session

- **`main` is the single source of truth.** Work on `main`, or merge your branch into `main` before ending the session. `STATE.md` on `main` is the current record.
- **At the start of every session, read `STATE.md` and `README.md` first.** Ignore notes, files or plans from an older workspace (scratch folders, an old `data/` folder, an earlier chat's memory): cloud workspaces expire, and anything not committed here is gone.
- **At the end of every session, and at the end of every working day, update `STATE.md`** (done, running, secret names, open tasks, issues), **then commit and push it**, and merge it into `main`.
- **Secrets are never written to the repo**, not even in `STATE.md`: names only, never values (see `product_research/README.md`, "Secrets").
- Run every command from the repo root (the shared `data/` folder is there and is not committed).
- Competitor list: after a run, commit and push `competitor_list/not_listed.jsonl`, or the next session checks those shops again.

## Working with the owner

- The owner is **Matthias The Great**. Refer to them as they/them.
- Write to the owner in **plain, short, full sentences without jargon**. Give numbers and row numbers, not code.
- **Show before you change:** before deleting rows or changing many rows at once, show the owner the exact list and wait for their OK. A "done" or "go" for one step is not an OK for the next one.
- **"Continue without my confirmation" covers only the step the owner named**, never the rounds or steps after it. Ask again before each new round.
- When the owner names a list of shops, count them back (duplicates included) and say if something doesn't match.
- Never send Slack messages and never create a schedule until the owner decides. Don't open pull requests unless the owner asks.
- Don't get around bot checks or blocks (Cloudflare, the web archive blocks the cloud): report them instead.
- When the cloud computer restarts or is wiped, say so plainly, say what was lost, and carry on from the sheet and the repo.

## Competitor list rules (owner's decisions)

**Never lose information.**
- Never write in, and never delete a row with something in, the **"Owner notes"** column.
- Never remove or overwrite important information: shop domains, Facebook page names and IDs, top product names, other stores, "Found in". A recheck only **adds** new items to these columns.
- A recheck may update Status, Active / not active, Checked on, Funnel hosts and the proof link (only when the new value isn't empty). When something changed, add one sentence to the end of Notes ("Rechecked DATE: status changed from … to … (why)"); never rewrite Notes.

**Funnelish proof** (applies to every row, old and new):
- *Funnelish confirmed*: at least 5 "funnelish" markers on a page of the shop, **or** DNS shows the shop (or its www) points to Funnelish (a CNAME containing "funnelish").
- *Not Funnelish*: no proof, and an own page loads as Shopify, Heyflow or another real page (at least 3,000 bytes, not Cloudflare, not parked or for sale).
- *Can't check* (pages don't load): "Probably Funnelish" when at least 30% of the ad links look like funnel links, otherwise "Probably not Funnelish".
- These 10 shops are **Funnelish confirmed by the owner and are never rechecked**: lavira-shop.com, kylariblog.com, zelevoria.com, veltana.com, miselorablog.com, zelinablog.com, amaliablog.com, lorantia.com, elverrashop.com, calira-shop.com.

**Active** means ads are running right now (Meta Ad Library, or the links a Facebook page runs now) **and** the funnel page loads (not Cloudflare, not parked).

**Proven competitor** (column with "Proven competitor" / "Not proven competitor"):
- Proven: the owner's proven lists, the winning funnels in `product_research/docs/winning_funnels_seed.csv`, shops the owner names as winners (for example the OG winners qartel.co, lioralife.com, aromaevasion.com, bewegungsmeister.de, alluria.de, vitanorr.com, karlundlina.de), and **the other stores of proven shops, several links deep** (the owner approved this chain rule).
- Not proven: shops that come only from AdTruffle, GetHookd or ClickUp.

**Which shops go in the tab:**
- Funnelish confirmed or Probably Funnelish, or any proven competitor.
- Left out: shops that aren't proven and aren't Funnelish, and shops with no ads at all. Record them in `competitor_list/not_listed.jsonl`.
- **Random-looking addresses stay out** (throwaway ad, redirect and tracking domains like fm6zf7ar1nm.com), unless Funnelish is confirmed on them (`junk.py`). The owner removed 151 of them plus clickbank.net on 20 Nov and wants them out. Real brands with numbers in the name stay (care4vitality.com is a real competitor, im8health.com). Show the owner the list before removing any more.

**Main niches:** read from the ad texts (`niche.py`), format "Skin care (anti-aging, eye bags), Joints & pain (knees)". Never use Adheart's verticals ("nutra", "ecomm", "novel").

**Rounds:**
- Order used for new sources: other stores of proven shops, then ClickUp, then AdTruffle, then GetHookd.
- "Following other stores" (the other stores of the newest shops) is **one round per owner's go**. `run_chain.sh` stops after one round by default.
- Write each shop to the sheet as soon as it is checked, so a stopped run loses nothing. After a run, give the owner a short summary: shops added, Funnelish and Active counts, proven vs not proven, what was skipped and why.

**Sheet scripts:** the competitor list writes only through `comp_receiver.gs` (the "Funnelish Competitors" spreadsheet, `COMP_URL`). Product Research uses `auto_pr_receiver.gs` (old spreadsheet, `AUTO_PR_URL`). The old "Funnelish Competitors" tab in the Product & Creative Research spreadsheet is only a backup and is not updated. Any `.gs` change needs the owner to publish a new version; give them short steps.

## Git

- Commit and push to `main`. Never put model names or identifiers in commits, code or docs.
