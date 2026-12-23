# Deal Scout: handoff

**Written:** 2026-11-18 · **Owner:** pjmerica · **Local path:** `C:\Users\pjmer\Documents\deal-scout`
**Repo:** https://github.com/pjmerica/deal-scout · **Live:** https://pjmerica.github.io/deal-scout/
**Sibling:** Card Scout (`Documents\card-scout`, https://pjmerica.github.io/card-scout/), which has its own `HANDOFF.md`

Read this first, then `README.md` (features and scoring) and the code. This file holds what the code doesn't tell you:
the owner's decisions, how things break, and how to check your work. **`CHANGELOG.md` lists every change since the
first commit; add an entry there in the same commit as every change** (owner, 2026-11-27: "document all prior and
future changes").

---

## 1. Read first: the owner's decisions

| Date | Decision |
|---|---|
| 2026-11-18 | **Clothing first.** Clothing deals get ×1.6 + 12 (`config.CLOTHING_MULTIPLIER`). Non-clothing still appears and is never hidden by the gender filter. |
| 2026-11-18 | **Black Friday deals only on this site.** Credit cards, Rakuten cash back, card news and the playbook moved to Card Scout. Don't re-merge. The only bridge is the small stack-hint badges (§7). |
| 2026-11-18 | **Men's / Women's / Kids switch.** Unisex items and storewide sales count as "Everyone" and **appear in both Men's and Women's views** (owner confirmed). |
| 2026-11-18 | ~~**Runs until January 17, 2027, no keepalive.**~~ **Superseded 2026-12-23: no end date** (row below). The switch is still there: a date (YYYY-MM-DD) in `END_DATE` (`scout.yml`'s `guard` job and `keeper.yml`) stops scheduled runs and the keeper chain after that day, while manual runs and pushes still work. |
| 2026-11-18 | From the improvement list, the owner **declined for now**: size filter, watch-list alerts, hourly runs over Thanksgiving weekend, enabling Reddit. They're in the backlog (§12); ask before doing them. |
| 2026-12-22 | **Hourly, around the clock, for free; a few bad deals must not freeze the site** (owner: "deal scout keeps failing. We should make it more recurring and see if we can keep it going for free.. and make it as good as possible"). Replaces the 3-hour cadence and the declined "hourly runs" above. `keeper.yml` (a self-renewing GitHub Actions job, free on a public repo) starts a scrape whenever the data is 55 min old; scheduled builds leave off the deals that break the page and skip date-dependent test failures instead of stopping (Deploy row). `END_DATE` was left at 2027-01-17 that day; removed 2026-12-23 (next row). |
| 2026-12-23 | **Keep it going after January 17; be "as dialed in as possible on nintendo switch deals and ps5"** (owner: "yeah keep it going after. I want to be as dialed in as possible on nintendo switch deals and ps5"). **No end date:** `END_DATE: "none"` in `scout.yml` and `keeper.yml`; the PC task `DealScout-Refresh` has no end either (its 2027-01-18 end was removed), and `pc_refresh.py` keeps Card Scout's own 2027-01-17 end (the owner hasn't said to extend Card Scout). The keeper re-enables workflows GitHub turns off after 60 days without commits (`disabled_inactivity` only). **Switch and PS5:** the Watching item "Nintendo Switch 2" became **"Nintendo Switch"** (every Switch, its games, accessories, eShop / Online; Nintendo's own series even when the title doesn't say Switch) and **"PS5"** is new (consoles, games, DualSense, Portal, PS VR2, PS Plus / PSN cards, PlayStation sales). Each has a **Game sales** filter; store-wide game sales (Best Buy 12 Days of Gaming, GameStop, Woot, Amazon) go under both, a maker's own sale only under its console. Sources added: DealNews Video Games, 9to5Toys' Nintendo / Games / PlayStation guides, Nintendo Life, Push Square, 17 Slickdeals searches. News from those sites counts only when the title reads as a deal (`NEWS_MIXED_SOURCES`, `DEAL_SIGNAL`); clothes and merchandise (LEGO, figures, the movie) don't count (`WATCH_NOT_GARMENTS`, `GAMING_MERCH`). Links: `#watch/nintendo-switch` (old `#watch/nintendo-switch-2` still works), `#watch/ps5`. Still no alerts (declined 2026-11-18). |
| 2026-11-26 | **Watching list: Air Force 1s, Nintendo Switch 2 (all Switch + PS5 since 2026-12-23), Detroit gear, team-gear sales** ("big for deals for me"; "detroit sports gear deals and stuff like that"). `config.WATCH` (label + regex) gives every matching deal a 👀 badge and the **Watching** tab, and keeps it on the page whatever its score. Ranking is unchanged and there are no alerts. Filters (owner asked): a chip per watched thing with counts, then its own sub-filters (`config.WATCH_SUB`: Detroit by team, Switch 2 by consoles / accessories / games, team-gear sales by league); a max-price menu on every list; a 👀 badge on any card opens the Watching tab filtered to it. Each watched item also has its own Slickdeals searches. Detroit: deal sites post almost no team-specific gear (one Lions BBQ set in 12 searches), so the team-gear stores ('47, New Era, Ebbets, Charlie Hustle, Sportiqe, Homage, Junk Food) and the Detroit stores (Detroit City FC, Ink Detroit) are read directly; `config.WATCH_STORES` / `WATCH_PROMO_STORES`, and `shopify.scan_store` keeps up to 30 watched items per store. Not "Detroit" alone (Detroit Axle) or "Tigers" alone (LSU). |
| 2026-11-26 | **Gym deals, "especially ones in NYC", and "ones with basketball facilities too"** (owner). Deal sites barely post gym memberships and Google News turns up gyms in other states, so `gyms.py` reads 28 gyms' own pages (`config.GYMS`) every run and keeps the offer line each advertises ("Black Friday Sale: 50% off first two months + $0 join fee"); a line needs an occasion (Black Friday, holiday, New Year, "sale ends") and terms ($0 down, % off, free month, buy N get N). Each gym entry says where its NYC locations and basketball courts are, checked on the gym's own site 2026-11-26 (courts: Equinox Sports Club NY + East 61st, Life Time Sky, the Y, JCC Manhattan, Manny Cantor Center, Asphalt Green BPC, Chelsea Piers Field House, LA Fitness, 24 Hour Fitness); the card shows it on a 📍 line. Deal-site posts count too: membership phrases and chains (`config.GYM_MEMBERSHIP`), not bare "gym" (Nike "Gym Red", gym bags). Watching filters NYC / Basketball courts **overlap** (`WATCH_SUB_MULTI`), the rest are "Other gyms". Since 2026-11-27 home-gym equipment (`GYM_GEAR`) is its own Watching item, "Home gym gear" (Weights & racks / Cardio / Other gear): inside Gym deals its 73 items outnumbered and outranked the 13 gym offers. Membership offers carry no item price ("$0 join fee" is not a price) and skip the "Membership required" catch. planetfitness.com refuses scripts (403) from a PC; New York Sports Clubs / Lucille Roberts sometimes answer an empty 202 (bot check). Watched deals: up to `MAX_WATCHED` (400; 600 from 2026-11-27, 800 from 2026-12-23) kept whatever their score; past that they compete for ordinary slots (before, the overflow vanished). |
| 2026-11-26 | **End dates and timing on cards** (owner asked how long deals last). See §8b. |
| 2026-11-27 | **Jackets & coats on the Watching list** ("can you highlight jacket deals?"): every jacket, coat, parka, puffer, anorak, windbreaker, shacket, bomber, blazer or sport coat gets the 👀 badge (clothing items only, `WATCH_CLOTHING_ONLY`; not vests or a "Blazer Mini Dress"), with filters Blazers & sport coats / Puffers & down / Rain & shells / Fleece & sherpa / Leather & denim / Wool & dress coats / Other jackets; link `#watch/jackets-coats`. `MAX_WATCHED` 400 → 600. |
| 2026-11-27 | **Keep fixing and improving, and document every change** ("keep trying to fix and improve everything as much as possible and document all prior and future changes"). `CHANGELOG.md` has every change since the first commit; each new change adds an entry in the same commit (date, what, why). Standing permission to audit the live data and fix what's wrong; the §1 "declined for now" items still need the owner's OK. |
| 2026-12-10 | **Remove anything past its stated date or marked expired, and archive the deals as benchmarks** ("drop anything where the stated date has passed or expiration. We can archive the deals to use as benchmarks"). Gym pages and brand banners still up after their date are removed too (§8b). Every deal that comes off the page goes to the `archive` branch with why it left (§8c). Never rewrite or delete anything on that branch. |

---

## 2. Run, test, deploy

| Task | How |
|---|---|
| Run locally | `py -X utf8 deal_scout.py --open` (about 30–120 s). `--quick` skips brand stores and most searches |
| Logic tests | `py -X utf8 tests/test_scoring.py` (72 regression tests, one per fixed bug or feature). **A test must not depend on today's date:** pin the module's `NOW` (see `test_gym_deals_watch_and_filters`). One that didn't stopped every build from Dec 2 to Dec 9 |
| Change log | Add an entry to `CHANGELOG.md` with every change (newest first; date, what, why; hash once committed) |
| Page smoke test | `node tests/smoke.js site/index.html`: runs the page JS in a DOM stub, renders every tab × filter/gender variant, then **clicks every tab, chip, switch and button**. Fails on a throw, empty output, `undefined` or `NaN` |
| Real-browser check | `tools/shots.js` (headless Chrome over CDP, both sites, desktop + phone screenshots). See its header for usage |
| Health | `py -X utf8 tools/health.py` locally (prints only). In CI, `--issue` manages the health issue (§9) |
| Deploy | `.github/workflows/scout.yml`: push to `main`, manual (`gh workflow run scout.yml`), or started by one of three layers, about **hourly** since 2026-12-22 (README "Refresh schedule"): (1) **`keeper.yml`** (`tools/keeper.py`), one long job that checks the live data every 5 min and starts a scrape once it is 55 min old, unless a build is queued or running or one failed in the last 50 min; before GitHub's 6-hour job limit (at 345 min) it starts its successor (`-f parent=<run id>`), and its hourly cron (`41 * * * *`) only restarts a broken chain: a keeper gives way to an older one that has run 3+ min (not its parent), so two never run side by side for long. Free on a public repo; it holds 1 of the account's 20 concurrent job slots (the election recording chains that needed them ended Dec 15). Stop: `gh workflow disable keeper.yml` and cancel the running keeper run. (2) `scout.yml`'s own cron `17 * * * *`; the `guard` job skips it while the live `deals.json` is under 55 min old and built from the current commit. GitHub's scheduler is best-effort here (runs came 3-14 h apart). (3) **The Windows task `DealScout-Refresh` on the owner's PC** (owner said yes 2026-11-27): `tools/pc_refresh.py` (pyw.exe, only while the owner is logged in and the PC is awake) every 30 min and at logon, with no end date since 2026-12-23 (Card Scout stops at its own 2027-01-17 inside the script); it starts Deal Scout at 120+ min and Card Scout's `cards.yml` at 230+ min, unless a run is queued, running or failed in the last 50 min. Log `%LOCALAPPDATA%\DealScout\pc_refresh.log`; remove: `Unregister-ScheduledTask -TaskName DealScout-Refresh -Confirm:$false`. Runs queue instead of cancelling each other (`cancel-in-progress: false`). Order: tests → scrape → smoke → summary → health (always) → Pages → archive (§8c). **On a push every check must pass; a failure keeps the last good build live.** **Scheduled and manual runs don't freeze on a few bad deals or a date-dependent test** (2026-12-22, after two freezes: Dec 2-9, a test that read today's date, 19 builds; Dec 22, a deal whose description was a URL ending in "-undefined", 13 builds, 25 h): the smoke test scrubs "undefined"/NaN out of the data's strings (only the page code can trip it); if the page still fails, `tests/smoke.js --find-bad quarantine.json` bisects for the deals that cause it (up to 10, 8-min budget, ~1 min per deal), `tools/quarantine.py` drops them from `deals.json`, the page and the CSV, and the smoke test must pass again; no small set of deals explaining it = a page bug, build stops. A Logic tests failure on a commit whose push run passed them is reported (`TESTS_LATE`) and the build goes on. `tools/health.py` lists both (5+ quarantined deals = a problem that opens the issue, fewer = a note). |
| Test the alert | `gh workflow run scout.yml -f health_test=true` opens the health issue; the next normal run closes it |

Nothing generated is committed to `main` (`site/` and `archive_out/` are gitignored). Pages source is "GitHub Actions".
The one exception is the deal archive, which CI commits to its own `archive` branch (§8c).

---

## 3. Data flow

```
feeds.py (RSS: Slickdeals ×~90 searches, DealNews, Hip2Save, editors…) ─┐
shopify.py (229 brand stores: sale collections, homepage promo)       ─┼─> scoring.process (dedupe, classify, gender,
                                                                        │     pricing, codes)
history.load (previous history.json from the live site)               ─┘          │
                                                    history.apply (NEW, price drop, fake-sale) 
                                                    stacks.apply (Card Scout badges)          
                                                    scoring.score_all (quality score, tiers)  
                                                    write_outputs -> site/index.html (data embedded),
                                                                     deals.json, deals.csv, history.json
archive.load_previous (the live deals.json) ──> archive.departures / promos -> archive_out/records.jsonl
                                                 -> CI `archive` job -> `archive` branch (§8c)
```

---

## 4. Sources and how they break

- **Slickdeals RSS** (`newsearch.php?...&rss=1`): frontpage, popular, hot deals, plus keyword searches in `config.py`.
  The "Thumb Score" is parsed from `content:encoded`. Pagination doesn't work (page 2 = page 1). **Multi-word queries
  are sent quoted** (`sd_url`): unquoted, "free people" matched any post containing both words. Frontpage/Popular
  membership is applied to every copy of the thread (`cross_feed_flags`).
  **Store name** (`feeds.sd_store`, since 2026-11-18): the first outclick link carries `data-store-slug="macys"`
  (about 88% of items), and most descriptions open "Macy's [macys.com] has…" ("X via Amazon" → Amazon). The slug wins, named
  through `feeds.SLUG_NAMES`, or with the description's spelling when the two agree. Before this, 48% of feed deals had no
  store (only "at Amazon" in a title was read); after, about 13% (user posts that name no store).
- **DealNews RSS**: has `<retailer>`, `<price>`, `<staffPick>`, `<expires>`. Its category IDs are odd: **c205 is Kids' Clothes,
  not men's**, and c206, c207 and c208 return **travel** deals (until 2026-11-25 the "Women's" and "Shoes" feeds were c207/c208,
  so they never had a clothing item). Men's and Women's are filters on c202 (`/c202/Clothing-Accessories/f1/Mens/`,
  `f2/Womens/`); shoes are c280, coats c489, jeans c515, hoodies c866, activewear c487, kids' shoes c559. The category
  page's links list the rest. **Check a new DealNews feed's titles before adding it.** Summaries contain price-history
  phrases ("best price we could find by $X").
- **Dappered** (menswear deal blog) and **TechBargains** (general deals) were added 2026-11-25, plus Gear Patrol, The
  Strategist (its feedburner address; `nymag.com/strategist/rss/` is dead), Marie Claire, Elle and Vogue as roundup feeds.
  Checked and left out: Kicks Deals, Fat Kid Deals, DealsOfAmerica, DealSea, Mashable deals, InStyle, Real Simple, Today
  (no feed or blocked); Put This On, BuzzFeed Shopping, Sneaker News, Primer (not sale posts).
- **Krazy Coupon Lady** was removed 2026-11-26: every feed address serves the same frozen 1,700-post archive (newest
  post 8 days old, median 50 days), so nothing reached the page. Re-check `thekrazycouponlady.com/rss` some time.
- **Hypebeast** answers from a home connection but not from GitHub's runners, so it shows "unavailable" in CI. Not broken.
- **camelcamelcamel top drops**: kept only at 20%+ drop. Titles read "down X% ($saving) to $price from $orig".
- **Blocked or useless, don't retry:** Reddit (403/429 without OAuth keys), Dealmoon, Wirecutter, Uniqlo, J.Crew,
  TopCashback, cashbackmonitor, camelcamelcamel popular (Cloudflare), Brad's Deals and blackfriday.com (no feeds).
- **Symptom of breakage:** a source shows "unavailable" or 0 in the How it works → Sources table, and the health issue opens.

---

## 5. Brand stores (`shopify.py`): the fragile part

- **Shopify rate-limits by IP across all its stores** (429, `Retry-After: 60`). After a few dozen requests from your PC,
  *every* Shopify store returns 429 for a while, including stores you never touched. **So local runs scan only ~20 of 205
  stores. Judge brand-store health from the cloud run, never from a local run.** A 429 when probing a new store means
  "Shopify store, throttled" (probably fine from CI); a 404 means it doesn't expose `/products.json`.
- Per store, about 3–4 requests: `/collections.json` → pick up to 2 sale handles by score (`_handle_score`: exact
  `sale`/`black-friday` > `bfcm-*` > `*-sale` > outlet/archive; old years and department slices penalized) → 1–2 product
  pages → fallback `/products.json` if few sale items. `fetch(max_wait=6)` gives up rather than sleeping 60 s.
  A slow second pass retries stores that returned nothing.
- **Images:** always append `width=400` (`&` if the URL already has `?v=`). Without it Allbirds served 3.9 MB PNGs and
  thumbnails showed blank.
- **Variants:** stores list each colour or inseam as its own product. `collapse_variants` keeps the deepest discount per
  base title (text before ` | `, ` - `, `(`) and the page shows "+N more colors/sizes".
- **Homepage promo** (`promo_from_html`): the smallest element around each "% off" that explains itself (Black
  Friday / sitewide / everything…), excluding sign-up, next-order, filter-menu and product-grid text. A promo code is taken
  from the surrounding block **only if that block holds a single promo** (Steve Madden's bar paired a 50% promo with
  another slide's code). Three or more different "% off" values with no dollar amount is a **filter menu, not a promo**
  (Faithfull's "20% Off Sale 30% Off Sale … 70% Off Sale" ranked as a 70% sitewide sale); tiered offers ("30% off $100,
  40% off $200") name dollar amounts and are kept. "70-80% off" counts as up to 80%. `TRAILING_NAV` strips "SHOP: …" and
  "SHOP WINTER ARRIVALS"-style navigation.
- Stores that stopped exposing data: Buck Mason, Rhone, Vuori, Bombas, SKIMS, Spanx (404). **To add stores:** list them in
  `tools/store_candidates.txt`, run `gh workflow run probe.yml` (it checks from CI, where nothing is throttled; results are
  on the run summary), then add the open ones to `brands.SHOPIFY_STORES` with their `BASELINE`, `PREMIUM` and
  `BRAND_AUDIENCE` entries. 55 stores (women's, shoes, kids, outdoor) were added this way on 2026-11-18, for 136 total,
  and 69 more on 2026-11-25, for 205. `store_candidates.txt` lists every store already probed and why it was left out,
  plus the open ones with nothing on sale yet, to re-probe later. Bag-first brands (Herschel, Dagne Dover,
  Mission Workshop) were left out on purpose: bags count as clothing accessories and would crowd the clothing.
- **Stores with a sitewide promo but 0 items on sale** (Toad&Co, Jenni Kayne, Ten Thousand, Cuyana, Rails): they take the
  discount at checkout, so `compare_at_price` is empty or equal to the price. Their promo still shows as a store-sale card.
  Not a scanner fault.
- **Collection choice** (`_handle_score`): Black Friday words count anywhere in a collection name ("30-off-mens-bfcm"), and
  collections named for another season lose 70 points ("july-sale", "labor-day-sale-2026" in November: Oliver Cabell's
  scan picked those until 2026-11-25). Names that say "not on sale" ("non-markdown-…", "all-products-minus-sale-items")
  are rejected.
- **Store names that are ordinary words** (Cuts, FRAME, MOTHER, Primary, Stance, Represent…) go in
  `brands.AMBIGUOUS_NAMES`. They are never matched in deal-site headlines ("price cuts" once tagged a TV deal as the brand
  Cuts). Their brand-store items still know their brand.
- Apparel brands that also sell home goods (Hill House, Cozy Earth, Barefoot Dreams): `config.CLOTHING_FALSE_POSITIVE`
  keeps duvets, pillows, throws and similar out of clothing.

---

## 6. Classification details worth knowing

- **Clothing:** `scoring.classify`, with terms in `config.CLOTHING_TERMS`. Brand-store items are clothing unless false-positive
  words appear. Materials (cashmere, merino, denim) count as clothing but **not** as a garment category. Department
  stores count only weakly (`WEAK_RETAILERS`), so Macy's fragrance isn't clothing.
- **False-positive words must be anchored** (`\bcruises?\b`, not `cruise`). A brand-store item that matches one is not clothing
  at all. Unanchored, "cruise" hid Allbirds', Rothy's and Filson's Cruiser line, "paint" a "Painted Floral" dress, "quilt"
  quilted vests and hoodies, "flight" a "Flight Hoodie", "tire" every "entire"/"attire", "cat " Target's Cat & Jack (fixed
  2026-11-25). Run any new word against `deals.json` titles before adding it.
- **Brand-store titles start with the store's name** ("Kickee Pants: Knot Headband"). Garment words and false-positive
  words are matched on the product part only (`product` in `scoring.classify`): before 2026-11-25 every Kickee Pants item
  was Bottoms and "Monday Swimwear: Cayman Necklace" Swimwear. "Dress" before sock/shirt/shoe/pants is not a dress.
- **Garment type (the chips on the Clothing tab).** `CLOTHING_TERMS` decides both *whether* an item is clothing and its type,
  so it holds only unambiguous words. Ambiguous ones ("top", "short", "tank", "trunk", "jean", "bikini", "bag") are in
  `config.CLOTHING_TAG_FALLBACK` and only fill in a missing type on an item that is **already** clothing, first match wins
  (`scoring.fallback_tags`). Then `CLOTHING_TAG_BRAND` covers one-garment stores that name products by model (Kizik, Sarah
  Flint, Stance). Storewide sales stay untagged. An item with no type disappears when someone picks a chip: on 2026-11-23,
  417 of 1,874 clothing deals had none; after the fix about 150 do, mostly storewide sales. The chip list is
  `CLOTH_CATS` in `template.html` (Swimwear added 2026-11-25): keep it in step with `CLOTHING_TERMS`.
- **Gender** (`gender.py`), in order: title words (handles curly apostrophes "Women’s", "unisex", "men's & women's") →
  **a kids' brand → Kids** unless the item is marked adult (Little Sleepies' `age:adult` tag, Tea Collection's "Adult
  Pajama Top"; before 2026-11-25 their girls' dresses landed in Women's) →
  garment hints (dress, skirt set, bra → Women's) → **structured retailer tags** (`gender:Men`, `division:Womens`) →
  free-text tags (**"color-family" is not "family" = unisex**: that bug labeled Faherty's men's shirts as unisex) → brand
  audience (`brands.BRAND_AUDIENCE`) → description → storewide sale → Everyone.
- **Pricing:** title first. Extras compound (50% + extra 30% = 65%). A final "$X down from $Y" price is never stacked
  again. "Extra X% off sale items" assumes a 30% base.
- **Brand names that are ordinary words, part 2** (`brands.CONTEXT_NAMES`: Diesel, Mango, Express): still matched in
  headlines, but counted only when the title starts with the brand or names a garment. Without it "8L Diesel" made a car jump
  starter clothing, "Lavender + Mango" Lysol wipes, "Keurig K-Express" a coffee maker. (`AMBIGUOUS_NAMES` is the stricter
  list: never matched in headlines at all.) Garment words in other senses are in `config.CLOTHING_FALSE_POSITIVE`
  (compression *massager*, *thermal printer*, "Tee Off", *cable tie*, "no vest needed", ebooks). Clothing gets ×1.6 + 12, so
  every false positive also jumps up the rankings: when you spot one on the live site, add the word and a test.
- **Store names** (`scoring.tidy_store`): "Woot! An Amazon Company" → Woot, "Best Buy Locations" → Best Buy, "Newegg ahead of
  Black Friday" → Newegg, "Macys.com" → Macy's; spelling variants of stores in `feeds.SLUG_NAMES` fold into one name. A store
  matters for the per-store cap on the Best tab, the Card Scout badges and the brand baseline, so check those when you
  change store extraction.
- **Gender and stores:** a store's audience counts only for a storewide sale. Macy's sells to everyone, but a sweater at
  Macy's isn't unisex, so it stays unlabeled (the page offers "+ N unlabeled"). A brand that sells to everyone (Nike) ranks
  below a description naming one audience ("Foot Locker has the Nike Men's…" → Men's).

---

## 7. Card Scout stack hints (`stacks.py`): a cross-repo contract

Each build reads `https://pjmerica.github.io/card-scout/cards.json` and uses
`portals[].store` with `portals[].rakuten` / `portals[].befrugal` → `rate/pct/url/elevated` (since 2026-12-09; it falls
back to `rakuten[].store/rate/pct/url/elevated` if `portals` is missing) and
`news[].title/link/card_category/retailers/age_days/warnings`. A deal's 💸 badge shows the best portal rate, and the
tooltip lists every portal. Store names are matched by normalized name, with a
prefix match only when it's unambiguous ("Saks" matches nothing because there are two Saks stores). If you change those fields
in Card Scout, update `stacks.py` in the same change (Card Scout's HANDOFF §4b says the same).

---

## 8. History and the fake-sale detector (`history.py`)

- Loaded from the live site at the start of every CI run (nothing committed). If the site is down, history restarts and
  the health check notes it.
- Per item: first/last seen, price, min, first original price, and a price series (changes only, last 30). Kept 30 days.
- `orig_raised` (−15) and `was_cheaper` (−10, 14-day window) apply to **retailer-verified** prices only. Deal-site
  headline prices are too noisy to judge. Tracking started 2026-11-18, so expect the first flags in late November.
- `first_seen` goes to the page. Brand-store cards say "On sale since Nov 20 · 6 days" ("since at least" for items
  already up in the first run, `tracking_since`). Feed cards say when the deal was posted.

## 8b. End dates (`ends.py`, 2026-11-26)

- `scoring.process` sets `it.expires` (UTC ISO) from DealNews's `<expires>` field, or from the deal's words via
  `ends.find_end`: "Ends 12/1", "through November 30", "11/22-11/27", "11/30 only", "today only", "ends Sunday",
  "ends Cyber Monday", "ends in 2 days". The end of that day in US Eastern. Deals already over are dropped; within 36 h
  they get "Ends soon" (+3). The page shows ⏰ on the card and has an "Ending soonest" sort; the Brands tab shows
  `promo_ends`.
- Rules learned from the live data: the **title's** date beats the summary's (daily-deal threads list earlier deals with
  their own dates); a **stated date beats relative words** ("Through November 29th ... free shipping ends today" is a Nov 29
  sale); "today" and weekdays count from the **posting** day; days and holidays need a firm end word ("wait until Black
  Friday" is not an end); "last day" alone is not an end ("Last Day for FREE Shipping"); "by"/"before" are shipping cutoffs,
  except after a sign-up verb (`ACTION_BY`: "Book by December 2", "Join ... by November 30"; not "order by" or "use by");
  "Cyber Monday is ending soon" is that day's end (`EVENT_ENDING`); months are whole words ("Decor 3-5"); dates outside
  posted −1 to +75 days are ignored.
- **Pages read live (since 2026-12-10, owner: "drop anything where the stated date has passed").** Gym pages and brand
  homepage banners have no posting date, so they're read with `ends.find_end_seen(text, now)`, which keeps a stated date
  up to 60 days in the past (and tries last year's date in January). A gym offer past its date gets that `expires` and
  `scoring.process` drops it. A brand banner past its date is blanked by `shopify.split_ended_promo` (no promo, code or
  promo item; the store's sale items are live prices and stay), and its text goes to the archive. Before this, a past
  date was ignored, so "Join by November 30" and "CYBER MONDAY IS ENDING SOON" stayed up in December with no end date.
  A banner that just says "Black Friday Sale" with no end words stays: that is not a stated date.
- **Marked expired:** `scoring.EXPIRED` ("(Expired) ...", "[Dead]", "Expired:", "deal has expired", "no longer
  available") removes the deal (Slickdeals had "(Expired) Apple - 11-inch iPad Air" on 2026-12-10). The old -40 catch
  matched bare "dead" and "until sold out", which sank "Red Dead Redemption PS5 $14.99" and "...the Dead of Winter";
  the catch is now "May be sold out" only (`sold out` not after "until"/"while", `out of stock`).
- `process(raw, dropped)` appends each removed deal as `(item, "ended" | "expired", end ISO)` for the archive.
- **DealNews's `<expires>` is "posted + 90 days" when it doesn't know** (223 of ~500 posts on 2026-11-26): ignored, as is
  anything more than 45 days out. The rest (1-36 days) are real.
- Coverage on 2026-11-26: about 1 in 4 deals on the page has an end date, mostly DealNews plus ~65 from the text.
- How long deals stay up, from history.json (Nov 18-26): two-thirds of brand-store markdowns and Slickdeals posts drop
  out within a day, ~90% within three days. Dropping out of a feed isn't always the sale ending (RSS only shows the newest
  posts), so it's a lower bound. The "How it works" tab says so.

## 8c. The deal archive (`archive.py`, 2026-12-10)

Owner: "We can archive the deals to use as benchmarks." Every deal the page showed is archived once when it comes off.
- **How:** `archive.load_previous` reads the previous page (the live `deals.json` in CI; locally `site/deals.json` before
  it's overwritten). `archive.departures` writes a record for each deal on it that isn't on this run's page, with a
  `reason`: `ended` (stated date passed), `expired` (title says so), `delisted` (in no feed or store sale any more) or
  `off_page` (still listed, ranked off; archived again if it returns and leaves). Each record is the page item plus
  `key`, `last_seen`, `archived`, `ended`, and the history's `min_price` / `price_series`. `archive.promos` records brand
  banners that `ended`, were `replaced` or `removed` (call it before `history.apply_promos`, which overwrites the old
  text); `hist["promos"]` marks them (`ended`, `gone`) so each is archived once, and a banner that comes back unchanged
  is not NEW. A promo's `last_seen` is the previous page's time only if that page showed it (the first run's 118 backlog
  promos got a wrong one; the branch README says so).
- **Matching:** page items carry `hk` (the history key) when it differs from their link; older pages are matched by link.
- **Storage:** `archive_out/records.jsonl` + `meta.json` (gitignored) -> uploaded by the build job -> the `archive` job
  (after a successful deploy; it and `final-snapshot` are the only jobs with `contents: write`, and neither runs scraper
  code) commits it to the **`archive` branch** as
  `deals/YYYY-MM/<build time>.jsonl`. The branch's README lists every field. It is protected (no force-push, no
  deletion). `backfill/` holds the live history.json and deals.json from 03:33 UTC Dec 10, 2026, taken before history
  pruning (30 days) would drop the Black Friday weeks: 34,555 deals' prices since Nov 18, without titles.
  `final-snapshot` saves the last page and history to `final/` once, on the first scheduled run after `END_DATE` (if one is
  ever set again: none since 2026-12-23).
- **If the previous page can't be read** nothing is archived that run, and the health issue gets a note. A run that
  doesn't deploy archives nothing; the next one compares against the page that is still live, so nothing is lost or
  doubled. If the `archive` job itself fails after a deploy (it retries the push 3 times), that run's records are
  lost; the run shows as failed in Actions and the records stay downloadable as the `archive-records` artifact for 7
  days.
- **Reading it:** `git fetch origin archive` and `git show origin/archive:README.md`, or browse the branch on GitHub.

---

## 9. Health issue (`tools/health.py`)

Runs last, `if: always()`, with each step's outcome. Problems: a failed CI step, under 85% of sources online (Reddit
excluded), fewer than max(60, 60%) of brand stores readable, under 1,000 deals or 400 clothing deals, or a critical feed empty.
Notes, which don't open the issue on their own: history reset, Card Scout data unavailable, previous page unreadable (nothing
archived that run, §8c).
It keeps **one** issue titled "Site health: needs attention": creates it, edits it and comments when the problem list
changes (signature in an HTML comment), and closes it when clear. Needs `permissions: issues: write`. Verified end to end
on 2026-11-18 (issue #1 opened by the test switch and closed by the next run).

---

## 10. Page weight

The data is embedded in `index.html`. `write_outputs.slim()` omits empty or default fields (the page restores them on
load: see the `for(const i of items)` block in `template.html`), drops brand-store summaries, strips tracking params
(`strip_tracking` keeps the host as given), leaves out non-clothing deals below `MIN_NONCLOTHING_SCORE`, and keeps 12
thumbnails per brand. **Which 2,400 deals go on the page** is `scoring.pick_for_page`: each brand store keeps its best 8
(`MAX_ITEMS_PER_STORE`), feed deals get first claim on 1,300 slots (`FEED_SLOTS`), unused room goes to the other side.
Without it, the 205 stores' markdowns filled every slot on 2026-11-25 (non-clothing deals 478 -> 91, Slickdeals/DealNews
clothing 576 -> 348); after it, 500 non-clothing, 800 feed clothing and 1,100 brand-store items from 162 stores. Adding
stores or feeds changes the balance: check those counts in `deals.json` afterwards.

Live size went from 3.2 MB to 2.1 MB raw (~600 KB to ~465 KB compressed) on 2026-11-18; with 205 stores' Brands cards
it was 2.7 MB raw / ~550 KB transferred on 2026-11-25. If you add a field the page uses, make sure it survives `slim()`
or gets a default on load.

---

## 11. Lessons learned (save yourself the time)

- **Windows:** use `py`, not `python`. Pass `-X utf8` (the console is cp1252). `py -I` ignores `PYTHONIOENCODING`.
- **Don't put Python patch code in Bash heredocs:** backslashes got mangled (`\b` turned into a backspace character in
  `scoring.py`). Write a patch script to a file and run that. If it happens, check with `grep -P '\x08'`.
- **The smoke test must click things.** Rendering every tab passed while a tab-click handler threw on a removed state
  field. That bug was live for about an hour.
- **Look at the real page** (`tools/shots.js`) after UI work. The DOM-stub smoke test can't see images, layout or
  overflow.
- Slickdeals's "credit card" search returns wallets and microSD cards. Keyword searches need junk filters.
- **Audit the live data, not just the tests.** Download `https://pjmerica.github.io/deal-scout/deals.json` and look at
  clothing items with no garment tag, the `store` values, and the brand-sale promo texts. That's how the 2026-11-18
  evening fixes were found (Lysol wipes and jump starters in Clothing, 48% of feed deals with no store, a filter menu read
  as a 70% sale). All tests passed while those were live.
- GitHub cron can start runs late. A manual `gh workflow run` is fine at any time.

---

## 12. Backlog (ideas, not commitments; ask the owner)

- Declined for now (§1): **size filter** (Shopify variants carry sizes and stock), **watch-list alerts** (could reuse the
  health-issue mechanism), **hourly runs Thanksgiving–Cyber Monday**, **Reddit keys** (r/frugalmalefashion and
  r/frugalfemalefashion are the best clothing sources missing).
- More brand stores: done 2026-11-18 (55 added). Paige returned 429 from CI on two probes (the second on the evening of
  2026-11-18), so it's left out. Don't retry it.
- Slickdeals searches for big retailers that block scraping: done 2026-11-18 (about 40 added to `SLICKDEALS_CLOTHING_QUERIES`).
- ~~Page packaging: load data as a separate file to shrink transfer~~ **checked 2026-11-18, not worth it:** GitHub Pages
  already gzips `index.html` (2.4 MB raw → 497 KB transferred), so a separate data file transfers about the same, and
  `fetch` is blocked on file:// pages, so `--open` would stop working. If phones ever feel slow to parse, embed the data
  as `<script type="application/json">` and `JSON.parse` it (and update `tests/smoke.js`).
- Checked 2026-11-18, left alone: a higher per-store cap on the Best tab for big retailers (Amazon, Walmart, eBay). Most
  of their crowded-out deals are blocked by the per-brand cap anyway (Adidas, Nike, Carhartt); a cap of 3 changed about 3
  of 60 picks, mostly by adding no-name Amazon items.
