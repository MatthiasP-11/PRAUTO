# Flow B: Funnelish Competitors

One of the two automations in PRAUTO (the other is [`../product_research/`](../product_research/)). It builds and keeps up the **"Funnelish Competitors"** tab: every competitor shop that uses Funnelish, with its other stores, Facebook pages, funnel proof, top products, markets, niches and status. The owner writes in the "Owner notes" column; the code never changes or deletes a row that has an owner note.

Run every command from the repo root: the scripts read and write the shared `data/` folder there (mostly `data/competitors/`). The run scripts (`run_*.sh`) change to the repo root themselves.

### What the automation remembers between sessions

`data/` only lives in the session that made it, so nothing the next round needs is kept there any more (`sheet_state.py`):

- **Shops already in the tab**, their "Other stores", Status, activity and Notes: read from the sheet at the start of every run.
- **Proven competitors:** the domains in `product_research/docs/winning_funnels_seed.csv`, every shop the sheet marks "Proven competitor", and the "Other stores" of those, several links deep.
- **Shops checked and left out of the tab** (not Funnelish, no ads, random-looking address): `competitor_list/not_listed.jsonl`, committed. `bulk_competitors.py` adds a line for each. **Commit and push it after every run**, or the next session checks those shops again.

- **Copies of the research tabs** (for "Found in"): not kept. Instead, `found_in.py` asks the sheet which research tabs mention a shop (receiver step `find_shops`, version 10 of `auto_pr_receiver.gs`), so the big tabs are never copied. `bulk_competitors.py` stops with a clear message if that step is not published yet.

`python3 competitor_list/sheet_state.py` prints a summary (rows, proven shops, not-listed shops, other stores not checked yet) and writes nothing.

## Files

### Main steps

| File | What it does |
|---|---|
| `competitors_at.py` | Step 1: collects Funnelish competitors from AdTruffle (every Funnelish ad in our 11 countries, by niche and reach band). Uses the AdTruffle client in `../product_research/sweep.py`. |
| `build_competitors.py` | Gathers the evidence for each shop from every source: the dumped sheet tabs, ClickUp (`data/catalogue.json` from `../product_research/catalogue.py`), AdTruffle, GetHookd sweeps and resolved Ad Library pages. |
| `bulk_competitors.py` | Fills the tab in bulk. For each shop it uses Adheart, Meta's Ad Library and a visit to the funnel, then writes the rows. `--discover` follows a list of new shops, and `--state` saves progress so a run can resume. |
| `round2.py` | Round 2: shops that are not on the owner's proven tabs (other stores, ClickUp competitor links, AdTruffle, GetHookd). |
| `round3.py` | The next rounds ("Following other stores"): the other stores of the shops added in the round before. `--from`, `--out`. |
| `fill_proven.py` | Fills the "Proven competitor" column. |
| `tier.py` | The tier rule (A, B, C, D) of flow C's plan, section 4, worked out from Status, Proven competitor and Active. |
| `fill_added_tier.py` | Fills "Added on" (only empty cells, from "Checked on") and "Tier" for every row. Dry run by default; `--write` adds the two columns if missing, writes them (one write per column) and turns on the light colour for rows added in the last 7 days. `run_chain.sh` runs it after `fill_proven.py`, and `bulk_competitors.py` sets both for each new shop ("Added on" = today) and the Tier on each recheck. |
| `fill_niches.py` | Fills "Main niches" from the ad texts. |
| `make_proven_other.py` | Writes `data/competitors/proven_other.json`, the other stores of proven shops, for a look at the list (no script needs it any more). |
| `found_in.py` | Which research tabs mention a shop, for "Found in" (asks the sheet, reads only). Test: `python3 competitor_list/found_in.py shop.com`. |
| `dump_sheets.py` | Copies the research tabs of both spreadsheets into `data/competitors/sheets/` (reads only), so new shops get every tab that mentions them in "Found in". Replaced by `found_in.py`, which is the main way since 23 Nov. |
| `sheet_state.py` | What the list already knows, from the sheet and `not_listed.jsonl` (see above). |
| `not_listed.jsonl` | Shops checked and left out of the tab, with the reason and date. |
| `comp_receiver.gs` | The Apps Script web app bound to the competitor spreadsheet (version 3): `ping`, `read_tab`, `comp_setup`, `comp_add_cols`, `comp_dropdown`, `comp_write`, `comp_set_col`, `comp_new_colour`, `comp_delete`, and flow C's own tabs (`alr_setup`, `alr_rows`, `alr_append`, `alr_set_ads`, `alr_set_fields`, `log_append`; see [`../ad_library_research/README.md`](../ad_library_research/README.md)). A filled "Added on" is never changed, "Owner notes" never written. After any change the owner publishes it: Deploy → Manage deployments → pencil → Version: New version → Deploy. |

### Helpers

| File | What it does |
|---|---|
| `adheart.py` | Adheart API client (the proxy adds the key), cached in `data/competitors/adheart/`. |
| `adheart_profile.py` | One competitor's profile from Adheart, checked against Meta's Ad Library and the live funnel. |
| `meta_status.py` | Checks on the public Ad Library whether ads are still active (headless Chromium, no login). |
| `meta_pages_check.py` | The links of the ads a Facebook page is running right now (Ad Library, no login). |
| `resolve_ads.py` | Turns Meta ad IDs into page ID, page name and landing link. |
| `niche.py` | Reads a shop's main niches from its ad texts, in the owner's format. |
| `rx.py` | Sends one request to `comp_receiver.gs` and returns its answer. Retries network errors and Google's busy answers, and stops with an error on a wrong secret or unknown tab. `python3 competitor_list/rx.py` pings the receiver. |
| `junk.py` | Spots throwaway ad, redirect and tracking domains, which stay out of the list. |

### Run scripts (rounds so far)

`run_recheck.sh`, `run_rounds.sh`, `run_round2.sh`, `resume_round2.sh`, `run_r2b.sh`, `run_r2c.sh`, `run_round3.sh`, `run_round4.sh` and `run_chain.sh`. Each one runs a round of `bulk_competitors.py` in 3 parallel parts and then `fill_proven.py`. `run_chain.sh` follows other stores for one round and then stops (`ROUNDS=n` for more): each next round needs the owner's go. `fix_recheck.py` was a one-off repair of the first recheck (18 Nov).

## Secrets

`COMP_URL` (the competitor spreadsheet's web app) and `AUTO_PR_SECRET` (the shared secret), read from the environment or the macOS keychain like the product research secrets. Never stored in this repository.
