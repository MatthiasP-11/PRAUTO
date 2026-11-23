# PRAUTO

PRAUTO is the name of the repo and the project. It holds two automations, called **flow A (Product Research)** and **flow B (Funnelish Competitors)**, and a third one being built, **flow C (Ad Library Research)**. The old name "Auto PR" for flow A is no longer used, because it sounded too much like PRAUTO. (The sheet tab is still called "Auto PR", and the script and secrets keep their `auto_pr` / `AUTO_PR_` names until they are renamed together.) Each one has its own folder with its own code, docs and README.

| Folder | Automation | Writes to |
|---|---|---|
| [`product_research/`](product_research/) | **Flow A: Product Research**: finds proven competitor funnels and their ads, checks them against the owner's rules and writes rows for approval. The PRD, memo and owner's rules are in `product_research/docs/`. | "Auto PR" tab of the *Product & Creative Research* sheet (`auto_pr_receiver.gs`) |
| [`competitor_list/`](competitor_list/) | **Flow B: Funnelish Competitors**: builds the list of competitor shops that use Funnelish, with their pages, other stores, proof, niches and status. | "Funnelish Competitors" tab of the competitor spreadsheet (`comp_receiver.gs`) |
| [`ad_library_research/`](ad_library_research/) | **Flow C: Ad Library Research** (approved 23 Nov, being built): finds winning products by pulling the ads of the shops on the competitor list from the Meta Ad Library (Adheart when needed), checks them against the owner's rules and writes rows for approval. Reads the competitor list, never changes it. Plan: [`ad_library_research/PLAN.md`](ad_library_research/PLAN.md). | "Ad Library Research" and "Activity log" tabs of the competitor spreadsheet (`comp_receiver.gs` version 3, waiting to be published) |

The two folders share some pieces:

- **`data/`** at the repo root holds the run data of both automations and is not committed. Run every command from the repo root.
- **The competitor list uses code and data from product research:** the AdTruffle client (`product_research/sweep.py`), the ClickUp catalogue (`data/catalogue.json`) and saved AdTruffle and GetHookd sweeps.
- **Secrets** are never stored in this repository (see `product_research/README.md`, "Secrets").

## Rules for every session

- **`main` is the single source of truth.** Work on `main`, or merge your branch into `main` before ending the session. [`CLAUDE.md`](CLAUDE.md) on `main` is the current record (rules and current state).
- **At the start of every session, read [`CLAUDE.md`](CLAUDE.md) and this README first.** They are the current record. Ignore notes, files or plans from an older workspace (scratch folders, an old `data/` folder, an earlier chat's memory): cloud workspaces expire, and anything not committed here is gone.
- **At the end of every session, and at the end of every working day, update the "Current state" part of `CLAUDE.md`** (done, running, secret names, open tasks, issues), **then commit and push it.**
