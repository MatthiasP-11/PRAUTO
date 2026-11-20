# Product research automation

_Build-intent memo (Checkpoint 1). Matthias The Great | 2026-11-12_

**Constraint:** Every new and relaunch funnel depends on finding strong competitor ads by hand, and that work takes three people today: Mary Ann searches, Matthias The Great approves each product, and Diane checks each row a second time.
**Initiative:** standalone (product research only; ad research, Mary Ann's second task, gets its own memo later)

---

## Problem & Cost

Product research is the first step of every funnel launch, and today it is done entirely by hand. Mary Ann searches Adheart, Afterlib, Adtruffle and the Meta Ad Library for competitor ads with high reach in a short time. She judges by eye whether we have already used an ad, by comparing it against three sheets (the Creative Source Tracker, Creative research B&H and Prod research B&H). Then Matthias The Great approves or rejects every product, and Diane re-checks the rows. Since September 2025 about 3,600 products have gone through this, and only about 60% were approved. That means roughly two products in every five cost all three people time and produced nothing. Matthias The Great put it plainly on 2026-10-14: "we need to figure out a way that you don't have to do PR, me approving and Diane checking each twice".

Leaving it unsolved costs us in three ways. First, it costs a lot of hours every working day: Mary Ann's research, Matthias The Great's approvals and Diane's double-check. Second, the output is capped by one person's searching. Mary Ann's target is 4 new funnels and 4 relaunches a day over 6 days, which is 24 of each a week, and every one depends on her finding them. Third, the choice of what to copy rests on a hunch rather than evidence. The analysis of the 100 funnels with more than €1k profit showed they came from 78 different competitors, with Kylari the only repeat source of note. Nobody is systematically watching those proven competitors today.

## Value & Why Now

If this is solved, a full research list arrives twice a week without anyone searching. Each row is already checked against the rules Matthias The Great uses when he rejects products: too expensive, not enough reach, or an ad we have already used. Matthias The Great keeps the final yes or no on every row, but more of the rows deserve a yes. Diane's double-check goes away. Mary Ann's research time is freed for other work. The list also covers the proven competitors every time, which no person can do reliably.

Why now: the winners analysis (2026-11-12) has just shown where profitable funnels come from, so the system can start from a list of proven competitors instead of from scratch. Matthias The Great has also just set the rules for this work: which countries count, the reach and price thresholds, ZA taking relaunches only, and that a copied funnel counts as a relaunch whatever its domain. Those rules are what make the research automatable. Product research is the first of Mary Ann's two tasks to be automated; ad research follows.

## Scope

**What it is:** A twice-weekly list of competitor products and their best ads, already checked against Matthias The Great's rules. The list sorts each product into a new funnel (CH only) or a relaunch of a funnel we already run (ZA and/or CH), and Matthias The Great approves each row.

**What it is NOT:**
- It is not ad research, which is Mary Ann's second task, about finding creatives for funnels that are already running. That gets its own memo.
- It does not replace Matthias The Great's approval. Every row still gets his yes or no.
- It does not name new products, build or edit funnels, order samples, or launch anything. It stops at the approved list.
- It does not propose new funnels for ZA, because ZA takes relaunches only.
- It does not look at competitors that are not on Funnelish, or at countries outside the agreed list (FR, BE, NL, UK, IE, DE, DK, NO, SE, FI, AT and CH, plus IT, ES and PT for competitors that do not offer cash on delivery).
- It does not decide what Mary Ann does with the freed time. That is Matthias The Great's call, made separately.
- In the first version it does not catch a competitor re-uploading an ad we already used under a new ad ID. That can come later.

## Success Definition

We'll know this is solved when, for four weeks in a row (eight runs):
- each run delivers at least 12 new-funnel products and 12 relaunch products that Matthias The Great approves;
- at least 80% of the rows he receives are approved, up from about 60% today;
- none of the approved rows uses an ad we had already used;
- Mary Ann spends no time searching for products, and Diane does no second check.

## The Ask

Go. The proposition holds: three people's recurring time and a capped output, against a list built on evidence about where winners come from. Proceed to `/prd` to design how it is built. The PRD must first prove three things work, because the whole design rests on them: reach data for ads in the non-EU countries (UK, NO, CH), tracing Afterlib share links back to Meta ad IDs, and recognising a copied funnel by its content.
