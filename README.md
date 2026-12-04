# Untold digest: setup (about 10 minutes)

A free GitHub job reads 123 feeds (see the additions at the bottom; only some were tested) every night at 3:17 a.m. Central, drops anything older than 48 hours (longer for journals), merges stories several outlets cover, ranks by your keywords, and publishes small text files the newspaper reads in ONE fetch instead of searching and bouncing.

## Set up
1. Sign in to GitHub (free account) and create a **public** repository named `untold-digest` (GitHub Pages is free only for public repos; it holds only headlines, links and short summaries).
2. Upload everything in this folder, keeping the folders (`.github/workflows/digest.yml`, `digest.py`, `feeds.json`, `docs/`).
3. Settings > Actions > General > Workflow permissions: choose **Read and write**.
4. Actions tab > "nightly-digest" > **Run workflow** (first run).
5. Settings > Pages > Source: **Deploy from a branch**, branch `main`, folder `/docs`.
6. Open `https://<your-name>.github.io/untold-digest/index.txt` and `status.txt`. `status.txt` shows which feeds opened from GitHub: OK / STALE / EMPTY / FAIL. Fix or set `"off": true` on broken feeds in `feeds.json`.
7. Send that index.txt link to Claude to test that the newspaper's fetch tool can open it.

## What each file is
- `docs/top.txt` (best 25 items across all desks), plus `front.txt`, `science.txt`, `work.txt`, `faithlocal.txt`, `letters.txt` (grouped sections: first 4 items per section have summaries, the rest one-line headlines).
- `docs/blindspots.txt`: stories several outlets covered today (a ready list for the Blindspots table).
- `docs/status.txt`: feed health. `docs/state.json`: first-seen dates (kept 21 days).
- `feeds.json`: feeds, per-feed age limit, section, rating, keyword lists. Ratings with `?` are guesses; check AllSides.

## Notes and limits
- Feed addresses were written from the working list tested through the paper's fetch tool; a few (Global Cement, CSM, Fed, APS, Quanta) are best-known addresses and have NOT been tested from GitHub. Trust `status.txt`.
- Orchard, Poetry and most Faith have no feeds: those desks still search.
- Nothing from declined outlets (NYT, WSJ, AP, Reuters, etc.), and no aggregator that reposts them. Add feeds only for outlets the paper can open.
- Items are headlines and summaries only. The paper must open the original page before using any fact.
- To add a feed, add a line to `feeds.json`. To test locally: `python3 digest.py`.

## Feed tests (Dec 3, 2026, through the paper's fetch tool)
- Added and confirmed fresh: PBS, CBS, Fox News, Breitbart, Daily Beast, Tangle, KFGO, Tax Foundation, USDA releases, Federal Register (cement), Lutheran Witness, Literary Hub, Aeon, Noema, Quanta (corrected address), Fed press releases, APS Physics, CSM.
- Empty at test time (weekend/between updates): arXiv physics.acc-ph and hep-ex. Kept, status shows EMPTY until they update.
- Not usable, left out: Brookings, Valley News Live (stale since Oct), Becket, NewPages, Epoch Times (pages, not feeds); CBO, EIA, Semafor (robots disallow); Works in Progress (error). Global Cement is switched off (error): retry from GitHub.
- Ratings with "?" are my best guess; verify at allsides.com.
- The script now recovers from cut-off feeds (keeps complete items) and reads RSS 1.0/RDF.

## Feed additions (Dec 3)
Now 76 feeds. Added: 19 Dive feeds (Retail, CFO, Banking, Payments, Supply Chain, Marketing, Restaurant, CIO, Cybersecurity, HR, Utility, Manufacturing, Facilities, Multifamily, Smart Cities, Trucking, K-12, Higher Ed, Healthcare), plus FreightWaves, Physics World, Symmetry, CERN News, Phys.org, Nature News, PRL, Defense News, Politico, Christianity Today, First Things, Poetry Foundation, Poets & Writers. New sections: business, supplychain.
Not every new URL was tested before packaging: check docs/status.txt after the first run; FAIL or EMPTY rows are feeds to fix or turn off ("off": true).
Still thin as RSS: accelerator labs (Fermilab and CERN only), poetry deadlines, precast bids. These need page-watch (hash a submissions or bid page and flag changes); not built yet.

## Feed additions (second batch)
Now ~140 feeds. New sections: chemistry, law, math, crypto. Added: Sub Club (weekly new-call and deadline lists, found via Chill Subs), arXiv acc-ph, SciPost, C&EN and other chemistry journals, legal outlets, builders exchanges and DOTs, math blogs, IACR, Trail of Bits, Schneier, NIST.
URLs were written from each outlet's usual pattern, not tested (no internet in the build session). The first Actions run writes docs/status.txt; fix or switch off FAIL/EMPTY rows.
Chill Subs itself has no confirmed RSS; builders exchanges and BidClerk/Dodge/PlanHub mostly need page-watch (not built).

## Optimization (Dec 3)
- Parallel fetching (12 at a time): the nightly run takes about a minute.
- Slow feeds (max_age 336+ hours) are fetched weekly, not nightly (override with "every_hours").
- top.txt: best 25 items across every desk. The paper reads index.txt then top.txt, and opens a section file only when a desk needs more. That is usually 2 reads instead of 15.
- min_score: noisy sections (business, law, math, crypto, chemistry, supplychain, health, local) drop items that match none of the reader's keywords unless several outlets ran them.
- Per-feed take 8, per-section cap 12, summaries 140 chars. Edit these in feeds.json.

## Combined files, Latin (Dec 3)
No source or section was cut. Output is now five group files plus top.txt: front (news, government, economics, defense, law), science (science, atom, chemistry, math, crypto), work (concrete, supplychain, business, agriculture), faithlocal (faith, local, health), letters (poetry, deepdives, latin). Reading cost: index + top + 1 to 5 group files.
Depth: the first 4 items per section carry summary and links; the rest are one-line headlines; per-section cap 20 (cheap now). min_score filtering removed.
Latin section: Transparent Language, Rogue Classicism, Latinitium on; Ephemeris, NovaRoma, Fexingo, SAL are off (no feed address known; page-watch candidates). Yle ended Nuntii Latini in 2019.
Edit the "files" map in feeds.json to regroup.

## Latin column (Dec 3)
NEWSPAPER_RULES.txt rule 6 adds a facing-column Latin/English feature: word of the day, a 2-4 line public-domain passage, and a Latin headline. English is Claude's own translation, labeled. Sunday adds a word study and quiz. The digest feeds it from letters.txt (latin section).
