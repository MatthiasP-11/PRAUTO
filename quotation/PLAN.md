# Flow D: approved rows to the quotation sheet

Code: `quotation/move_rows.py` (dry run by default, `--write` to write), through the `q_inspect` and `q_write` steps of `competitor_list/comp_receiver.gs` (version 9). Categories chosen per row: `quotation/categories.json`.

## Rules (owner approved, 27 Nov)

**Flow D: approved rows to the quotation sheet (owner, 27 Nov)**
A row of "Ad Library Research" is copied when Approved is ticked and "Moved to quotation sheet" isn't. Rows whose Market is only ZA are skipped. Each row goes into the next waiting row of "Prod research_OFFIC_CH" ("New Product Research"), after the last row with Category, Brand Name or links filled.
- A Date: today's date, written by the script (format like the rows above, e.g. 27-11-2026). The sheet's own script only fills it for edits by a person, not for edits by our script (owner chose this on 27 Nov).
- B Category: an option from the tab's own drop-down list; "Other" when nothing fits.
- C SKU: relaunch: our SKU from column F, written over the SKU already there. New product: left as it is.
- D–L: not touched.
- M Brand Name: "relaunch" for relaunches, "new product" for new products.
- N F Builder notes: not touched.
- O Advertorial link: the advertorial or listicle link (empty if none).
- P Competitor link: the product page link.
- Q FB link: the ad links of Ad 1 to Ad 6 (columns R, V, Y, AB, AE, AH), one per line in one cell.
- R and after: not touched.
After writing, "Moved to quotation sheet" is ticked. The quotation sheet's own script is never changed.
