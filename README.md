# PRAUTO

Product research automation for Tamart Ltd. It produces a list of competitor products that pass Matthias The Great's rules, writes it to the "Auto PR" tab of the Product & Creative Research sheet, and posts a short note in #product-research. Matthias The Great approves every row.

The design and its decisions live in the PRD in the owner's workspace (`_admin/prds/product-research-automation/`). This repository holds the code only.

| File | What it does |
|------|--------------|
| `catalogue.py` | Reads every ZA and CH funnel task from ClickUp: the SKU, product, own links, competitor links and used ad links. Writes `data/catalogue.json`. |
| `sweep.py` | Searches AdTruffle for Funnelish ads under the rules. It slices by niche and reach band to get past the 200-result cap, then opens each passing ad in full. Writes to `data/<run>/`. |
| `auto_pr_receiver.gs` | Apps Script web app bound to the sheet. It appends rows to "Auto PR" (a row whose key already exists is skipped) and reads the used-ad record from the three research tabs (`action: used_ads`). |

Secrets are never stored in this repository. The code reads them from the environment it runs in: `ADTRUFFLE_KEY`, `CLICKUP_TOKEN`, `AUTO_PR_URL` and `AUTO_PR_SECRET`. `data/` is not committed.
