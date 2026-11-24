# Owner's rules for product research (Matthias The Great)

_Every run reads this file and follows it. Last change: 2026-11-24 (rule 23: the season follows the date of the search). Last full update: 2026-11-16, after the owner went through the rule list point by point. Sources: the Feedback column of "Auto PR (test 1)" (12–13 Nov), "Auto PR" rows (13–14 Nov), his chat messages and his Slack note of 13 Nov. The owner's newest words win._

## 1. Where to look
1. **Sources:** AdTruffle and GetHookd. The winning ad (Ad 1) must land on a **Funnelish** page: an advertorial or listicle (ADV/LIS) **or straight on a Funnelish order page (PP)** — both are fine (owner, 17 Nov). Check the page code yourself (`img.funnelish.com`), not only the tool's label. A Shopify advertorial or product page is never allowed for Ad 1, however strong the product (owner, 17 Nov).
2. **Countries:** the ad ran in FR, BE, NL, GB, IE, DE, DK, SE, FI, AT or CH. An ad shown only in CH or NO has no reach figure and cannot be Ad 1.
3. **Proven competitors first:** the 76 shops in `docs/winning_funnels_seed.csv` (competitors we copied a funnel from that became a winner for us) are proven for us. **Look specifically at what they are running now** (their store and page ads on AdTruffle and GetHookd), not only at the general search.

## 2. The row is built on a proven funnel
4. **Ad 1 = the winning ad**, and the funnel in the row (ADV/LIS and PP links) is always **Ad 1's funnel**. Never put a funnel in a row that none of its ads lead to.
5. **Ad 1 passes every ad rule in full:** at least **8 days** active, at least **20,000 reach**, at least **1,000 reach per day**.
6. **If Ad 1's funnel page is offline,** switch the row to the competitor with the next-best winning ad for the same product whose Funnelish page still works; that ad becomes Ad 1. A dead page on any other ad in the row does not matter.
7. Ads **do not have to be live**. A strong ad that has stopped still proves the funnel. (Its link then goes to AdTruffle or GetHookd, see rule 27.)

## 3. The other ads in the row
8. **At least 5 ads per row, at most 6.** Each ad has its own "active since" (days) and "reach".
9. **Next come the same competitor's other ads for that funnel:** the ones with the **highest reach**, with at least **650 reach per day**. How many days they have run hardly matters. The more good ads the competitor runs on the funnel, the bigger the winner it probably was.
10. **Then, if needed, filler ads from other competitors:** the **exact same product** when the video or image is hard to edit, or a **very similar product** when it is easy to swap in ours. Never another kind of product, never clearly different packaging in a video that is hard to cut. Filler ads also need at least 650 reach per day.
11a. A funnel with fewer than 5 different own creatives may be filled with other shops' ads only when their product is the same or very similar (owner, 17 Nov); otherwise the funnel is dropped.
11. **If good fillers are scarce,** use more of the same competitor's ads for the funnel instead (still at least 650 reach per day).
12. **Order:** the funnel's own competitor's ads first, then the fillers; within each group, most total reach first.
13a. **The ad's angle must fit our funnel's angle:** no comparison ads ("the 5 best products", one winner among competitors) when our funnel is not a comparison (owner, 17 Nov, row 13).
13b. **Video fillers: the same kind of product**, not just the same problem: an eye cream is not an eyelid-lifting serum (owner, 17 Nov, row 14).
13c. **Video fillers must show a product that works the same way AND looks alike** (same mechanism, similar shape and colour): a dark-blue pen for our white pen is too hard to edit (row 13); anti-choking devices with a different mechanism (electric one-button, different pump) don't fit our plunger-and-mask device (row 17).
13d. **Image fillers are looser** (owner, 17 Nov): an image is easy to edit, so the product shown may differ in type, mechanism, shape or colour, as long as the ad sells the same result to the same audience and its angle fits our funnel (rule 13a still applies). The strict product checks (10, 13b, 13c) are for video ads.
13e. **Search wide before saying fillers are scarce** (owner, 17 Nov): for image fillers search by the result and the audience (e.g. "tired eyes", "younger eyes", "eye lift without surgery"), not only the product's name; use many words in every market language, the Meta Ad Library API, and the other ads of shops already in the row. Never stop at 4 ads after a narrow search.
13f. **Every ad must lead to a page that sells a physical product online** (a shop, funnel or order page with a way to buy) — own ads and fillers alike (owner, 17 Nov, row 14). No clinics or treatments, services, apps, courses, events, pure brand or awareness ads. Open the ad's landing page and check there is an order or cart option before adding it.
13. **Look at every ad before adding it** (never trust a tool's product label). No duplicates and no translations of another ad in the row.
14. **The ad must fit our funnel's audience.** Every ad must be one we could sell this product with, to the people our advertorial speaks to. Example: for a black-packaged product with an advertorial about the pain points of men over 45, do not use an ad starring an 18-year-old girl.

## 4. The order page
15. **Fully Funnelish preferred.** If there is no Funnelish order page, a **Shopify order page is also fine**, as long as Ad 1's advertorial or listicle is Funnelish. A funnel with no ADV/LIS (the ad goes straight to the order page) is fine when that order page is Funnelish.
16. **Price:** the cheapest offer a buyer can choose is **€65 or less** (or the same in CHF, GBP or kr).
17. **At most 2 variants in total:** 2 colours is fine, 2 sizes is fine; 2 colours *and* 2 sizes (4 options), or 3 or more of anything, is not. Pack sizes (1, 2, 3 pieces) are not variants.
18. **No quiz funnels.**

## 5. The product
19. **Pills, capsules and supplements:** at most **10%** of the rows. No complexes or syrups, no food, no e-books, PDFs or books.
20. **Sex products:** not for now (Meta is strict in Q4).
21. **Too branded** means only this: an **own-brand product that a dropshipping supplier cannot match**. Those specific products are out. A health-magazine or pharmacy style funnel is fine in itself.
22. **Low perceived value:** out when we could not sell it at a much higher price than the competitor (e.g. €14.95 cloths).
23. **Season:** offer products in their season; the season is worked out from **the date of the search**. Only two things are out (owner, 24 Nov): **summer products in winter** (December–February; e.g. fans and coolers, tanning, sunscreen, mosquito traps, garden weed killers) and **winter products in summer** (June–August; e.g. heaters, warming products, Christmas gifts). In spring and autumn, and for products without a season, everything is fine. **Lead time 3 weeks** (owner, 24 Nov): a product may come back 3 weeks before its own season comes near again, so summer products are fine again from about 8 February and winter products from about 10 August (ZA: the other way round, summer products from about 10 August, winter products from about 8 February). **For ZA the seasons are the other way round** (summer products out in June–August, winter products out in December–February).
24. **Shoes, clothing, bras, insoles and similar are allowed** when the funnel is fully Funnelish (ADV/LIS and/or PP) and has at most 2 variants (rule 17).

## 6. Used ads and repeats
25. **Never an ad we already used:** the three research tabs (Creative Source Tracker, Creative research B&H, Prod research B&H), ClickUp's "FB/Spy Advertisement Links" field, and the ads already in "Auto PR".
26. **The same product may come back in a later run, but never twice in the same run.** Do not skip shops: any shop may come back with any product.

## 7. Links and columns
27. **Ad links must open for the owner:** an ad still in the Meta Ad Library gets its Ad Library link; a stopped ad gets its AdTruffle link (`https://www.adtruffle.com/share/<Meta ad id>/scmw83bf`) or, if found on GetHookd, GetHookd's share link (both open without a login).
28. **PP link** = the order or checkout page; **ADV/LIS link** = the advertorial or listicle (empty if there is none).
29. **Products image link + Image:** a real product picture from the order page (not a logo or icon), shown in the Image cell like Mary Ann's sheet.
30. **Proven competitor:** "Yes" when the competitor's domain is one of the 76 shops in `docs/winning_funnels_seed.csv`.
31. Tick box in Approved turns green when ticked; dropdowns instead of free text where possible.

## 8. Relaunch or new, and our own funnels
32. **Relaunch or new depends on the market we launch in.** It is a **relaunch for ZA** only if we already tested that product in ZA; a **relaunch for CH** only if we already tested it in CH. A product tested in ZA but not in CH, launched in CH, is a **new funnel for CH**. (ZA takes relaunches only; CH takes new funnels and relaunches.)
33b. **To find an earlier card for the same product, compare product pictures**, not only names: shops rename the same product (Luminelle = LidLift = Oculis, card CHP442), and a card's saved competitor link can be one of our own domains (michelle-smit.com, mynuvira.ch).
33a. **Prove a relaunch, never guess it** (owner, 17 Nov): open the competitor funnel saved on the ClickUp card and the row's funnel side by side and compare product name, product pictures and what the product is. A similar name or the same problem is not enough. If the old funnel no longer loads, it is not a confirmed relaunch.
33. **Relaunch = the same product** with the same or a similar funnel. The same product in a totally different funnel and packaging counts as new. When unsure, call it new and say why in the Match note.
34. **Hold back, don't drop:** only when **the exact same product, with the same packaging, in the same or a similar funnel**, has the ClickUp status **"launched" or "ready for launch"** in that market. Other statuses, and other products of the same kind, do not count. A held-back product is **parked for a later run**, not thrown away. Note (owner, 17 Nov): ClickUp's "launched" status is not always updated when a campaign is switched off; "ready for launch" and the earlier statuses are reliable. Until we can read the ad accounts, a "launched" match is added as a relaunch with a warning in the Match note, not held back.

## 9. Run size
35. **Test phase: at least 8 rows per run, at most 10–12.** Look for the best products.

## 10. Gadget shops and repeat products (owner, 17 Nov)
36. **Gadget-shop competitors** (the Gluschwein network and similar: kaufjoy, jolietoile, rheinwing, lavonde, finebay, freiwing, lunesouri, vollstern): what counts is how long the ads ran, not so much reach. **Ad 1 must have run at least 40 days**, and the shop should run several strong ads. Their single-piece (1 pc) offer must cost about **$19 / €17 or more** (owner, 17 Nov; row 19 peeler was rejected).
37a. When two rows turn out to be the same funnel in different languages, the older row is dropped and the new row takes the best ads of both: the used-ad rule (25) does not block the older row's ads here. Every ad goes in by its reach; the ad with the least reach drops out when the row is full (owner, 17 Nov, rows 2/18).
37. **The same product from the same competitor in another market** (e.g. Velodent = Orelisse/Elvori/Veloren/Valmora): treat it as the same row. Compare the ads of both: when an ad exists in German, use the German version (no translation needed), even with less reach; add every other different ad too (row 20).
38. **Products image link must show the product itself** (packaging or the product in use), never a logo, banner, icon or person without the product (rows 18 and 19). **Look at the picture before adding it**: download it and view it, never pick it by file name or size.
39. **The ads' audience must match ours** (rule 14): young-influencer ads for a product we sell to 45+ don't fit (row 21).
40. **The SKU column is only for a real relaunch.** Fill in a ClickUp SKU only when that ClickUp card is the same product we are offering in the row (same product, same or similar funnel), so the row is a relaunch of that card. If the ClickUp product only solves the same problem (e.g. another nail-fungus product), leave SKU empty, set Kind to "New funnel", and mention the similar SKU in the Match note as information only. When unsure, do the same and say why (row 22: CHP626 was another nail-fungus product, not Myko).

## Products that did not work for us (do not offer)
- Pillowdaddy's neck therapy pillow ("Das Nacken-Therapiekissen") — owner, 17 Nov, row 15.

## Notes for funnel builders (from the Feedback column)
- SafePro X (row 16): build the funnel as an exact 1:1 copy of the competitor's, not our standard template.

## Good competitors to watch
- norinova.com and pureglowde.com, safe-pro.co, hautglenz.myfunnelish.com, sernalique.com, allyourvitals.com (from test-1 feedback), plus every shop in `docs/winning_funnels_seed.csv`.
