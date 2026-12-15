# Flow D: approved rows to the quotation sheet

Code: `quotation/move_rows.py` (dry run by default, `--write` to write), through the `q_inspect` and `q_write` steps of `competitor_list/comp_receiver.gs` (version 9). Categories chosen per row: `quotation/categories.json`.

## Rules (owner approved, 27 Nov)

**Flow D: approved rows to the quotation sheet (owner, 27 Nov)**
A row of "Ad Library Research" is copied when Approved is ticked and "Moved to quotation sheet" isn't. Rows whose Market is only ZA are skipped. Each row goes into the next waiting row of "Prod research_OFFIC_CH" ("New Product Research"), after the last row with Category, Brand Name or links filled.
- A Date: not touched (fills itself).
- B Category: an option from the tab's own drop-down list; "Other" when nothing fits.
- C SKU: relaunch: our SKU from column F, written over the SKU already there. New product: left as it is.
  From 3 Dec (owner): a relaunch SKU also gets the version of our funnel in ClickUp that it matches, for example CHP561_ADV2 (`quotation/funnel_version.py`). The relaunch row's advertorial and product page links are compared with the competitor links of the ClickUp cards with the same SKU:
  1. Same page: take that card's version.
  2. Same product name in the links: take that card's version. If several cards have the name, the one from the same shop wins.
  3. If still nothing matches, the row is held back and the owner is asked.
  Rows moved before 3 Dec keep their SKU without the version (owner).
- D–L: not touched.
- M Brand Name: "relaunch" for relaunches, "new product" for new products.
- N F Builder notes: not touched.
- O Advertorial link: the advertorial or listicle link (empty if none).
- P Competitor link: the product page link.
- Q FB link: the ad links of Ad 1 to Ad 6 (columns R, V, Y, AB, AE, AH), one per line in one cell.
- R and after: not touched.
After writing, "Moved to quotation sheet" is ticked. The quotation sheet's own script is never changed.

## Screenshot after every move (owner, 15 Dec)

After each move I send the owner a picture of the quotation sheet showing the header row and every row I wrote (columns A–Q). The picture comes from the sheet itself, not from my own data (`comp_receiver.gs` step `q_snapshot`, `quotation/snapshot.py`). If the picture can't be made, I say so and don't call the move done.
