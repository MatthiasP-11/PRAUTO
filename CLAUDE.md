# PRAUTO: instructions for Claude sessions

PRAUTO holds two automations: product research ("Auto PR", `product_research/`) and the competitor list ("Funnelish Competitors", `competitor_list/`). `README.md` explains both; each folder has its own README.

## Rules for every session

- **`main` is the single source of truth.** Work on `main`, or merge your branch into `main` before ending the session. `STATE.md` on `main` is the current record.
- **At the start of every session, read `STATE.md` and `README.md` first.** Ignore notes, files or plans from an older workspace (scratch folders, an old `data/` folder, an earlier chat's memory): cloud workspaces expire, and anything not committed here is gone.
- **At the end of every session, and at the end of every working day, update `STATE.md`** (done, running, secret names, open tasks, issues), **then commit and push it**, and merge it into `main`.
- **Secrets are never written to the repo**, not even in `STATE.md`: names only, never values (see `product_research/README.md`, "Secrets").
- Run every command from the repo root (the shared `data/` folder is there and is not committed).
- Competitor list: after a run, commit and push `competitor_list/not_listed.jsonl`, or the next session checks those shops again.
