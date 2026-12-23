# Changelog

Every change to Deal Scout, newest first. **Rule for every future change (people and agents):** add an entry here
in the same commit: the date, what changed on the site or in the logic, and why (the bug seen, or the owner's
request). Commit hashes are filled in once a change is committed. Owner decisions live in HANDOFF.md §1, and this
file links to them where one applies.

Live site: https://pjmerica.github.io/deal-scout/ · Repo: pjmerica/deal-scout

---

## 2026-12-23

### No end date; Nintendo Switch and PS5 covered as closely as possible
Owner: "yeah keep it going after. I want to be as dialed in as possible on nintendo switch deals and ps5."

**No end date (HANDOFF §1).** Deal Scout was set to stop on 2027-01-17. It now keeps running.
- `END_DATE` is `"none"` in `scout.yml`'s guard and in `keeper.yml`. `tools/keeper.py` reads `"none"` as no end; a
  date (YYYY-MM-DD) in either place still stops scheduled runs after that day. `scout.yml`'s guard then saves the
  final snapshot once, as before.
- `tools/pc_refresh.py`: each site now has its own end. Deal Scout has none. Card Scout keeps 2027-01-17, because the
  owner hasn't said otherwise for it. After that date the PC task refreshes Deal Scout only.
- The Windows task `DealScout-Refresh` had both triggers ending 2027-01-18 and a 52-day repeat. It now has no end
  date and repeats every 30 minutes indefinitely; its description says so.
- GitHub turns off a public repo's scheduled workflows after 60 days without commits. The keeper chain runs on
  `workflow_dispatch`, which that rule doesn't touch, but the backstop crons would be lost. Each keeper now turns back
  on any workflow GitHub switched off that way (`keeper.reenable_inactive`; never one switched off by hand).
- The page's seasonal logic already covers every month (header label, Shopify collection ranking). Only comments
  that said "until 2027-01-17" changed.
- The `archive` branch grows about 50 KB per hourly run (~1.2 MB a day before git compression): fine for years.

**Nintendo Switch (all of it, not only Switch 2).** The Watching item "Nintendo Switch 2" is now "Nintendo Switch".
Old `#watch/nintendo-switch-2` links still open it.
- **What it covers:**
  - Switch 1 / OLED / Lite and Switch 2;
  - Joy-Cons, amiibo, eShop cards and Switch Online;
  - any title saying "Nintendo", "for Switch", "(Switch)" or "Switch 1/2";
  - Nintendo's own series even when the title doesn't say Switch: Zelda, Mario Kart, Super Mario, Donkey Kong, Animal
    Crossing, Splatoon, Smash Bros., Xenoblade, Fire Emblem, Pikmin, Metroid, Kirby (as a game: not the vacuum
    brand), Switch Sports, new Pokémon games.
- **What it leaves out:**
  - light, network and Ethernet switches, and "Switch 2-Pack";
  - Nintendo clothes (a Nintendo T-shirt is clothing, not a console deal: `WATCH_NOT_GARMENTS`);
  - merchandise that names no console or game: LEGO sets, figures, plush, cards, the movie, lunch boxes
    (`GAMING_MERCH`, `GAMING_PLATFORM`). "LEGO Marvel Super Heroes for Nintendo Switch" is a game and stays.
- **Filters:**
  - Switch 2 consoles;
  - Switch / OLED / Lite consoles;
  - Accessories & amiibo;
  - eShop, Online & gift cards;
  - Game sales (new);
  - Games & other.

  A carrying case, grip kit or "Deluxe System Case" is an accessory, not a console. A console bundle may name its
  case.

**PS5 (new Watching item).** Covers:
- consoles and bundles;
- games;
- DualSense and other accessories;
- PlayStation Portal and PS VR2;
- PS Plus, PSN and PlayStation Store cards;
- PlayStation sales.

"PlayStation 4" / "PS4" alone and a PlayStation hoodie don't count. Filters:
- **Consoles & bundles.** "PlayStation 5 Digital 825gb + DualSense Controller" and a "Slim Digital Console with ...
  Accessories Kit" are consoles. A wall mount, a cooling stand, an SSD heatsink and a game's "PS5 Digital Editions" or
  "(PlayStation 5 Digital) @ PlayStation Store" are not.
- **Controllers & accessories.** Includes racing wheels, fight sticks and Pulse headsets and speakers.
- **PS Plus & gift cards.**
- **Game sales.** Includes the PSN sale megathreads, PS Store and Days of Play sales.
- **Games & other.**

**Store-wide game sales count for both** (`GAME_SALE`). Examples: Best Buy's 12 Days of Gaming, "Video Game Deals at
Amazon", GameStop's 12 Days of Deals, Woot's gaming sale, "Thousands of PS5 and Switch 2 games on sale".
- They are filed under each console's **Game sales**.
- A maker's own sale counts only for its console: Sony's Days of Play is not a Switch deal, and Nintendo's "Play the
  Hits" sale is not a PS5 one.
- Xbox-, PC- and Steam-only sales don't count, and neither do board games or gaming chairs and monitors.

**More sources.**
- **Feeds:**
  - DealNews Video Games;
  - 9to5Toys' Nintendo, Games and PlayStation guides;
  - Nintendo Life and Push Square (as articles).

  Checked 2026-12-22: DealNews 13 of 20 posts are gaming, the 9to5Toys guides 42/50, 32/50 and 27/29. Deku Deals, the
  9to5Toys ps5 / switch guide paths, CheapAssGamer's RSS and DealNews c197 (tools, not games) don't work.
- **17 more Slickdeals searches:** switch oled, switch lite, eshop, amiibo, nintendo switch online, switch 2 bundle,
  playstation 5, ps5 pro, ps5 slim, ps5 console, dualsense, ps plus, playstation plus, playstation portal, psn,
  playstation store, psvr2. In each, 14-25 of the 25 newest posts were gaming deals.

**News isn't a deal.** 9to5Toys, Nintendo Life and Push Square mix news with deals (`NEWS_MIXED_SOURCES`). For these
two watches, a post from them counts only when its title reads as a deal (`DEAL_SIGNAL`): a price, a % off, a sale,
deals, a discount, an all-time low, a pre-order, in stock, a promotion.
- Not "price" alone ("price increases"), "sales" ("sales top 17 million"), "drops" ("drops new trailer"), a bare
  "off" ("kicks off") or a bare "free" ("Free Expansion Teased", "Free PS5 Open World ... Microtransactions").
- Of today's 50 9to5Toys Nintendo-guide posts, the Directs, trailers and LEGO teasers drop out; "Mario Bros. Wonder
  and Animal Crossing Switch 2 editions hit Amazon all-time lows" stays.
- A deal post in the Nintendo / PlayStation guides, Nintendo Life or Push Square is watched even when its title names
  no console ("Kirby and the World Beyond pre-order discount now live"), unless it is merchandise or names Xbox / PC
  (`WATCH_GUIDE_SOURCES`).

**`MAX_WATCHED` 600 → 800.** The first live build with these rules had 684 watched deals on the page. 84 of them
(42 Switch, 29 PS5) were past the 600 guaranteed places and got in only through ordinary slots, where a low-scoring
game deal can lose. Each watched item's share (`MAX_WATCHED_PER_LABEL`, 200) is now guaranteed again. The page
isn't any bigger: watched deals come out of the same total. Result on the next build (538080a): Switch 155 → 186,
PS5 99 → 124, Home gym gear 37 → 67. Those deals had been dropped, not just moved to ordinary slots.

**Checked:**
- A full local run on 2026-12-23 found **157 Nintendo Switch deals and 101 PS5 deals**. The live site had 62 for
  "Nintendo Switch 2" and no PS5 item.
  - Switch: 16 Switch 2 consoles, 3 Switch / OLED / Lite, 35 accessories & amiibo, 6 eShop / Online / gift cards,
    12 game sales, 85 games & other.
  - PS5: 4 consoles, 10 controllers & accessories, 4 PS Plus & gift cards, 11 game sales, 70 games & other.
  - All 7 new feeds answered; the page smoke test passed.
- 450 real gaming titles were classified before and after the change.
- Every deal on the live site was re-classified: the new rules newly watch 16 deals, all real Switch/PS5 deals, and
  drop none. A lunch box, a brain-teaser puzzle and a PS Store game filed as a console were fixed along the way.

Tests: `test_switch_and_ps5_watches` (real titles from that day), plus no-end-date and inactivity checks in the
keeper test. Docs: README (Watching, sources, refresh schedule), HANDOFF §1.

## 2026-12-22

### Hourly refreshes around the clock, and a few bad deals no longer freeze the site
Owner: "deal scout keeps failing. We should make it more recurring and see if we can keep it going for free.. and make
it as good as possible."

**What failed.** Every build from 09:01 UTC Dec 22 failed at the page smoke test, 13 in a row, so the site kept Dec
22 01:22's deals for 25 hours. The page code was fine. A Slickdeals post ("Vineyard Vines 50% Off Holiday
Favorites") had as its whole description a forum-shortened URL ending in "-undefined". When the post was new, the
"new only" view showed it, and the test reads any "undefined" on the page as a code bug. This was the second freeze
this month: from Dec 2 to Dec 9, a test that read today's date stopped 19 builds. Both times the scraper was fine and
one strict check held back every refresh.

**Fixed:**
- **The smoke test checks only the page code.** It now spells "undefined" and "NaN" differently inside the data's
  strings before rendering (`scrub` in `tests/smoke.js`), so only text the page code prints can trip the check.
  `tests/smoke.js` now builds a fresh page context for each run.
- **Summaries that are only a link are dropped** (`deal_scout.page_summary`). They say nothing about the deal.
- **Scheduled and manual builds work around a few bad deals.**
  - When the page test fails, `tests/smoke.js --find-bad quarantine.json` bisects for the deals that cause it: up to
    10, within an 8-minute budget, about 1 minute per deal.
  - `tools/quarantine.py` drops them from `deals.json`, the page's embedded data and the CSV.
  - The smoke test must then pass, and the build goes live.
  - If no small set of deals explains the failure, it's a page bug and the build stops as before.
  - Checked by hand:
    - Today's Vineyard Vines deal marked as new fails the old test and passes the new one.
    - A deal with a text price (the page printed "$NaN") is found by itself among 2,472 in 67 s; the page passes
      without it.
    - A broken `render()` stops the build within a second.
- **A test that fails only because of the date no longer blocks scheduled builds.**
  - A scheduled or manual build whose logic tests fail goes on if this commit's push run passed them (looked up with
    `gh run list --commit`; needs `actions: read`). The code was tested when it was pushed, so the failure comes from
    the date or the data.
  - The health issue says so (`TESTS_LATE`).
- **Pushes still have to pass everything.**
- `tools/health.py` lists the deals that were left off: 5 or more is a problem that opens the issue, fewer is a note.

**More recurring, still free:**
- **New `keeper.yml`** (`tools/keeper.py`) is one long GitHub Actions job.
  - Every 5 minutes it reads the live data, and once the data is 55 minutes old it starts `scout.yml`.
  - It waits if a build is queued or running, and for 50 minutes after a failed build, so a broken build is retried
    hourly instead of every check.
  - After 345 minutes, under GitHub's 6-hour job limit, it starts its own successor and exits.
  - Its hourly cron only restarts the chain if it breaks. A keeper gives way to an older one that has run 3+ minutes
    (its parent excepted), so duplicates end within one check.
  - It is free because public repos pay nothing for Actions minutes. It holds 1 of the account's 20 concurrent job
    slots; in November this kind of chain was ruled out only because the election recording chains needed the slots
    until Dec 15.
  - It stops at `END_DATE` (2027-01-17, unchanged) and starts no successor.
- **`scout.yml`'s guard** now skips a scheduled run only while the data is under 55 minutes old (was 170). Its hourly
  cron is the second layer.
- **The PC task (`tools/pc_refresh.py`) is now the third layer.**
  - It starts Deal Scout at 2+ hours (was 170 minutes).
  - Like the keeper, it waits 50 minutes after a failed build: on Dec 22 it had started 8 builds that all failed the
    same way.
- Tests: `test_lone_url_summaries_dropped`, `test_quarantine_drops_blamed_deals`,
  `test_keeper_decides_when_to_scrape_and_when_to_give_way`.
- Docs: README "Refresh schedule", HANDOFF §1 (decision row) and the Deploy row.

## 2026-12-10

### Fix: archived promos' `last_seen` comes from the previous page
The first archive run on GitHub (`deals/2026-12/2026-12-10T1539Z.jsonl`) saved 412 records, 297 of them deals.
- 286 of the 297 deal records had their price history.
- 115 promos were marked `removed`, but only 1 of those was on the previous page. Before the archive, history never
  noted a banner coming down. So the first run caught up on every banner gone since Nov 18, and stamped them all with
  the previous build's time.
- `archive.promos` now takes the previous page. `last_seen` is that page's time only when it showed the promo, and is
  left out otherwise.
- The archive branch's README now explains the 118 affected records (114 removed, 4 replaced). They stay as written.

### Remove deals past their stated date or marked expired; archive every deal as a benchmark
Owner: "drop anything where the stated date has passed or expiration. We can archive the deals to use as benchmarks."
- **Gym pages and brand banners past their date.** These pages are read live, so `ends.find_end` used "now" as the
  posting time and ignored any date more than a day before it. A past date therefore read as "no end date", and the offer
  stayed up. Seen on Dec 9-10: JCC Manhattan's "Join ... by November 30" and Favorite Daughter's "CYBER MONDAY IS ENDING
  SOON". New `ends.find_end_seen` keeps a stated date up to 60 days back (last year's in January).
  - A gym offer past its date is removed by `scoring.process`.
  - A brand banner past its date is blanked by `shopify.split_ended_promo`: no promo text, code or promo item. The store's
    sale items are live prices and stay.
- **More stated ends:**
  - Sign-up deadlines (`ACTION_BY`: "Book by December 2", "join ... by"). It used to be gym-only; "order by" and
    "use by" stay non-ends.
  - "Cyber Monday is ending soon" (`EVENT_ENDING`).
- **Marked expired:** `scoring.EXPIRED` removes "(Expired) ...", "[Dead]", "Expired:", "deal has expired" and "no
  longer available". On Dec 10 Slickdeals listed "(Expired) Apple - 11-inch iPad Air".
  - The old -40 "May be expired / sold out" catch also matched bare "dead" and "until sold out". It sank "Red Dead
    Redemption PS5 $14.99", "...the Dead of Winter" and Priceline's "Book by December 2 or Until Sold Out".
  - It is now "May be sold out" only.
- **Archive** (`archive.py`, HANDOFF §8c):
  - Each build compares the previous live page with its own and records every deal that came off, with a reason:
    `ended`, `expired`, `delisted` (in no feed or store any more) or `off_page` (ranked off).
  - Each record has the deal as shown, plus Deal Scout's lowest recorded price and price series.
  - Brand promos are recorded when they end, are replaced or come down.
  - A new `archive` job, which runs after a successful deploy and is the only job with `contents: write` besides
    `final-snapshot`, commits them to the new `archive` branch as `deals/YYYY-MM/<build time>.jsonl`.
  - `final-snapshot` saves the last page and history once after `END_DATE`.
  - The branch starts with `backfill/`: the live history.json (34,555 deals' prices since Nov 18, before 30-day pruning
    starts dropping the Black Friday weeks on Dec 18) and the live page from 03:33 UTC Dec 10.
  - Page items now carry `hk` (their history key) when it differs from their link, so the next build can match them.
  - Pages from before `hk` are matched by link, and by the Slickdeals thread id or brand-store product read from it: an
    editor's retitle changes the link's slug.
- Checked locally against the 03:24 UTC page:
  - No deal still on the page was archived.
  - 30 `ended` records, all today-only or flash sales that ended overnight.
  - Price history was found for 1,938 of 1,976 records.
  - A back-to-back build archived 5 deals that had just left the feeds.
- Tests: `test_passed_dates_on_live_pages_and_signup_deadlines`, `test_expired_titles_removed_and_false_alarms_kept`,
  `test_stale_brand_banner_is_not_a_live_promo`, `test_archive_records_each_deal_once_with_why_it_left`,
  `test_archive_brand_promos_once`; `test_gym_deals_watch_and_filters` now expects a stale gym offer to be removed.
- Health issue: a note when the previous page couldn't be read (nothing archived that run).
- `strip_tracking` moved from `deal_scout.py` to `feeds.py` (`archive.py` needs it). `deal_scout.strip_tracking` still
  works.

## 2026-12-09

### Fix: the site had not updated since Dec 1 (a test that read today's date)
Every build from Dec 2 failed at the tests step (19 runs), so the live site kept Dec 1's deals and the "Site health"
issue stayed open. The scraper was fine; only the test was wrong. `test_gym_deals_watch_and_filters` reads a gym page
saying "join ... by November 30" and expected that end date, but `gyms.gym_item` dates the page "now". Once Nov 30 was
more than a day past, `ends._date` correctly returned no end date, and the test failed. The test now pins the clock
to Nov 25 (end date found) and to Dec 9 (no end date).

### Cash-back badges use the better of Rakuten and BeFrugal
Owner: "yeah do them". Card Scout added BeFrugal on 2026-12-08 and publishes both portals per store in `cards.json`
`portals[]`. `stacks.load` now reads that list (falling back to `rakuten[]` if it's missing) and keeps each store's
portals best rate first. On a tie, a flat rate beats "Up to", then Rakuten comes first.
- Deal cards show the best rate ("💸 BeFrugal 12%"). The tooltip lists both portals. Brand cards show both.
- The score bonus uses the best rate (still capped at 4 points), and the reason line names the portal. On Dec 9
  BeFrugal paid more at 56 of the 76 stores with a badge, e.g. Old Navy 9.1% vs Rakuten 2%.
- Stack entries in `deals.json` changed shape: `cash: [{portal, rate, pct, url, elev}]` replaces
  `rakuten/rpct/rurl/elev`.
- Test: `test_stack_cash_back_from_both_portals`; `test_stack_matching` uses the new shape.

### `tools/shots.js`: Card Scout's new tabs
It now clicks and screenshots Card Scout's Transfer bonuses and Bank bonuses tabs (added there on 2026-12-08), and
the Cash back and Bank tabs at phone width. Run against both sites on Dec 9: no JS errors and no horizontal overflow.

## 2026-11-30

### Fix: Old Navy and Banana Republic deals labelled "Gap"; a weight bench counted as clothing
Seen on the live site on Cyber Monday:
- **Store names.** Every Slickdeals Old Navy deal showed the store "Gap", and every Banana Republic Factory deal
  showed "Gap Factory". Slickdeals files Gap Inc.'s sister stores under the parent's store slug.
  - `feeds.sd_store` now takes the real store from the description or title when the slug is `gap` or `gap-factory`
    (`SD_SISTERS`).
  - `store_from_link` reads Gap Inc.'s subdomains: oldnavy.gap.com, bananarepublic.gap.com, athleta.gap.com and
    bananarepublicfactory.gapfactory.com.
- **Clothing check.** "Reebok Heavy Duty Flat Bench" counted as clothing, because Reebok is a clothing brand. It was
  filed under Clothing & Shoes and scored with the clothing multiplier.
  - The clothing false-positive list now covers the rest of the home-gym equipment: flat, incline and adjustable
    benches, Smith machines, power towers and cages, walking pads, ellipticals, spin bikes, pull-up bars, dip
    stations, bumper plates, cable machines, Pilates reformers and home gyms.
  - A bare "bench" is left out of the list, since Bench is also a clothing brand. Reformer grip socks and spin-bike
    shoes stay clothing.
- Tests: `test_slickdeals_store_names` (extended), `test_store_from_gap_subdomains`,
  `test_gym_equipment_is_not_clothing`.

Ops note: the owner's PC slept from 16:51 Nov 27 to 17:21 Nov 30 (local time), so `DealScout-Refresh` missed 145
runs. In that time GitHub's scheduler ran `scout.yml` only every 6 to 10 hours, and the live data was 646 minutes old
when the PC woke. The PC task can only fill gaps while the PC is awake. A refresh was started by hand at 17:31.

## 2026-11-27

### Fix: jackets crowded every other watched item off the page
The Jackets & coats deploy (`e5ba3ee`) matched 666 deals, not the ~165 estimated from the page. The other watched
items lost their guaranteed spots: Detroit gear went from 84 to 2, Air Force 1 from 27 to 8, Home gym gear from 79
to 8, Switch 2 from 57 to 17, and Gym deals from 13 to 0. Two causes:
- **Brand stores:** each brand store keeps up to 30 extra watched items (meant for Detroit caps at '47), so every
  store added 30 jackets.
- **No per-item limit:** the watched deals shared one 600-deal limit, ranked by score, and jackets (clothing) score
  highest.

Fixed:
- Brand stores keep no extra items for broad categories (`config.WATCH_BROAD`).
- Each watched item gets its own guaranteed share: its best `MAX_WATCHED_PER_LABEL` (200) deals, out of 600 in all.
- A test checks that 700 high-scoring jacket deals can't push out 13 low-scoring gym deals.

Also confirmed live: GitHub fired a scheduled run at 19:59 UTC, and the guard skipped it (data 91 min old, same
commit). That skip is no longer untested.

### `e5ba3ee` Jackets & coats highlighted; Card Scout refreshed from the PC too
- **Jackets & coats on the Watching list** (owner: "can you highlight jacket deals?").
  - Every jacket, coat, parka, puffer, anorak, windbreaker, shacket, bomber, blazer or sport coat gets the 👀
    Jackets & coats badge, a chip on the Watching tab and its own link, `#watch/jackets-coats`. That was about 165
    live deals.
  - Clothing items only, so not "book jacket" or "coat rack". Not vests, and not a "Blazer Mini Dress".
  - Filters (first match wins): Blazers & sport coats / Puffers & down / Rain & shells / Fleece & sherpa / Leather &
    denim / Wool & dress coats (needs a coat word: a "Shirt Jacket in Cotton Wool" isn't one) / Other jackets.
  - `MAX_WATCHED` went from 400 to 600, because the watched deals went from about 270 to 435. The page still holds
    2,400.
- **Card Scout is refreshed from the PC too** (owner: "yeah do that"). It had the same scheduler gap (runs 8-13 hours
  apart; its data was 12 hours old). `tools/pc_refresh.py` now starts Card Scout's `cards.yml` when its data is 230+
  minutes old, keeping its 4-hour cadence. Deal Scout's threshold is still 170 minutes, and it's the same task.
- **Fix:** under pyw.exe there is no console, so the script's final output flush crashed. The process then hung until
  its 2-minute stop, and the task reported result 1. That's fixed: a run takes about 4 seconds and returns 0.

### A direct link to each watched item
The owner asked "is there no tab for switch 2 or af1?" Each one is a chip inside the 👀 Watching tab. Now each also
has its own bookmarkable link that opens the Watching tab filtered to it:
- `#watch/air-force-1`, `#watch/nintendo-switch-2`, `#watch/detroit-gear`, `#watch/team-gear-sales`,
  `#watch/gym-deals` and `#watch/home-gym-gear`;
- picking one chip shows a "🔗 Link to just …" link to copy.
The smoke test checks the link and that no two items share one.

### `f7d7890` Refresh started from the owner's PC when GitHub's scheduler doesn't
The owner said yes to the outside trigger: the Windows scheduled task `DealScout-Refresh` (owner's PC) runs
`tools/pc_refresh.py` every 30 minutes and at logon, until 2027-01-18.
- **How it works:** the script reads the first 400 bytes of the live `deals.json`. It starts the workflow only when
  the data is 170+ minutes old and no run is already queued or running, so scrapes stay about 3 hours apart.
- **How it runs:** it matches the owner's other tasks: pyw.exe with no window, only while the owner is logged in,
  limited rights.
- **First real run:** at 12:07 it found the data 370 minutes old (the PC had slept, and GitHub ran once overnight)
  and started the update.
- **Sleep problem fixed:** a run started during a brief wake froze when the PC went back to sleep, stayed "Running"
  and blocked the next start (0x800710E0). The script now quits itself after 2 minutes.
- **Log:** `%LOCALAPPDATA%\DealScout\pc_refresh.log`. To remove the task: `Unregister-ScheduledTask -TaskName
  DealScout-Refresh -Confirm:$false`.

### Note: GitHub's scheduler didn't fire after the 3-hour fix
After the hourly-tries change (`cf72c56`), GitHub started no scheduled run at all from 02:07 to past 06:00 UTC, while
its status page showed Actions operational. The guard's skip logic is tested offline but not yet live. Pushes and
manual runs still deploy. HANDOFF's Deploy row lists the options, and an outside trigger is the owner's call.

### `7d6bf3c` Gym offers: no bare "% off" badge
Harbor Fitness topped Gym deals with a "75% off" badge, but that was 75% off a $149 registration fee. Gyms put their
percentage on different things (a fee, the first month, 12 months), so for offers read from gym sites the badge and
its score boost are dropped, and the offer line itself carries the terms. This replaces the earlier "50% off" badge
on Pure Barre's offer. Deal-site posts ("buy 2, get 1 free") keep their % off.

### `81c9cb1` Gym deals are gyms; home-gym equipment is its own Watching item
The owner asked for gym deals, especially in NYC and with basketball courts. Inside "Gym deals", 73 dumbbells and
treadmills outnumbered and outranked the 13 actual gym offers.
- **Gym deals** is now memberships and classes only, with filters NYC / Basketball courts / Other gyms.
- **Home gym gear** is a separate Watching item, with filters Weights & racks / Cardio / Other gear.
- Equipment keeps its price. Only membership terms ("$0 join fee") are not prices.

### `317edb4` Watching: "New for you"; gym equipment isn't clothing
- **"New for you" on the Watching tab.** Watched deals that appeared since you last opened the tab get a "New for
  you" badge, and each item's chip shows the count ("Gym deals 23 · 18 new").
  - The time of your last visit is kept in your browser only (localStorage, `ds-watch-seen`).
  - It isn't an alert: watch-list alerts were declined (HANDOFF §1). It only shows on the page.
  - The smoke test checks the badge and the chip count.
- **Gym equipment isn't clothing.** "CAP Rubber Coated Hex Dumbbell" showed an orange Accessories clothing tag ("cap"
  read as a hat).
  - Dumbbells, kettlebells, barbells (not Barbell Apparel), weight plates and benches, racks, treadmills, rowers,
    exercise bikes, yoga mats and resistance bands are now excluded from clothing. They stay in Gym deals → Home gym
    gear.
  - Items that aren't clothing no longer carry a garment tag at all.

### `c94694d` 6 more stores from a Black Friday re-probe
The 22 stores that were open on Nov 25 with nothing on sale were probed again on Black Friday, this time also
counting their sale collections. Added, with markdowns in their sale collection: YoungLA (57), M.Gemi (57), Greyson
(158), 3sixteen (39), Bodega (114). Alex Mill was added with 67 markdowns on its first product page. That makes 229
stores. Still nothing on sale: Pure Detroit, Original Retro Brand, Starter, Clare V. and others. They're listed in
`tools/store_candidates.txt` for a late-December re-probe.

### `2cb04eb` Store probe counts the sale collection too (tooling)
`tools/probe_stores.py` counted markdowns only on page 1 of a store's whole product list, which is mostly new
arrivals. Stores with a full "bfcm" collection showed 0 on sale. It now also reports markdowns in the sale collection
the scanner would pick (`in_sale_collection`).

### `b8a01ef` Sneaker models count as footwear
13 of 53 items from the new sneaker shops had no garment type, so the Footwear chip missed them: DTLR names the model
("Nike Air Force 1 Low LV8 Edge", "Javi Elevate Toddler", "Steve Madden Pryce Grade-School"). The footwear fallback
now knows sneaker models (Air Force 1, Air Max, Dunk, Jordan N, Kobe, Samba, Gazelle, 1906R, 990vN, clogs, slides) and
kids' shoe sizes (Grade-School, Pre-School, "... Toddler"). It applies only to clothing items with no garment word, so
"Jordan Retro 4 Tee" is still a top.

### `710fc1c` Ready for Cyber Monday, the holidays and January
The site runs until 2027-01-17, and several things assumed November:
- **Header label.** In January it would have said "Black Friday in 310 days" (it counted to next November), and on
  Cyber Monday itself it already said "Holiday sales season". The labels now run:
  - Black Friday in N days / tomorrow;
  - Black Friday weekend is on;
  - Cyber Monday is on;
  - Holiday sales season;
  - After-Christmas sales (from Dec 26);
  - New Year and winter clearance sales (January).
- **Brand-store collections.** Black Friday, Cyber and holiday collections count as current in November and
  December only. In January, a store's leftover "black-friday" collection loses to its "winter-sale",
  "boxing-day-sale" or "new-year-sale" (`shopify.SEASON_HANDLES`).
- **Slickdeals searches** added for the rest of the season: cyber week, green monday, holiday sale, after christmas,
  winter clearance, end of season sale.

### `706365d` Gym offers: Equinox's new offer, tidier headings
- Equinox changed its offer overnight to "Black Friday: Rest of the year on us ... Offer ends Black Friday", and the
  scanner dropped it: "on us", "rest of the year" and "free until" weren't counted as terms. They are now. The card
  shows it ending tonight (11:59 pm ET).
- Headings that ran into the offer get a colon:
  - "Black Friday Early Access Unlock $0 ..." → "Black Friday Early Access: Unlock $0 ...";
  - "Black Friday Special Buy 10 Classes" → "Black Friday Special: Buy 10 Classes";
  - "BLACK FRIDAY SALE For a limited time" → "Black Friday sale: For a limited time".

### `cad8d85` Prices: shipping minimums and "$X off" are not prices; "Levi's's" wording
- **The price reader took the first dollar amount in a headline.** For 72 live deals that was a shipping minimum, a
  discount or a coupon threshold, which also inflated their % off and let them through the "Under $50" filter:
  - "Levi's Black Friday Deals at Macy's: 40% to 75% off + free shipping w/ $39" showed a $39 price;
  - "Over $50 Off Meta Adventurer AI Glasses" showed $50 and 80% off;
  - "$20 off $100 coupon" showed $20;
  - "Keurig ... + $15 Kohl's Cash $64.79" showed $15.
- Now `scoring.headline_price` skips amounts after "w/", "on", "orders", "spend", "after", "$X off", "up to" or
  "save", and amounts followed by "off", "+ gift card", "Kohl's Cash", "back" or "bonus".
- "$X+" alone still counts as a starting price ("Slippers $3.12+"). "45% Off $29.99" is still $29.99.
- Store-wide sales now carry no price, so they show only under "Any price".
- **"54 pts deeper than Levi's's usual sale"** now reads "Levi's usual sale". Names ending in s get an apostrophe
  only: "Allbirds' usual sale".

### `056974c` 9 sneaker shops read directly, for Air Force 1 coverage
Result on the first run: Air Force 1 deals on the Watching tab went from 6 to 23, and all 9 shops were read (1,821
items on sale between them).
- Only 6 Air Force 1 deals were on the Watching tab: Nike, Foot Locker and Finish Line aren't readable.
- Sneaker shops that carry AF1s and run on Shopify were probed from CI (12 of 15 open). Added, with items on sale at
  the probe: DTLR (11), Social Status (28), Sneaker Politics (35), Concepts (46), Undefeated (44), Lapstone & Hammer
  (32), A Ma Maniere (7), Shoe Palace (4), Shop Nice Kicks (5). That makes 223 stores.
- Each keeps up to 30 watched items (AF1s, Detroit gear) on top of its best 8.
- Left out: Extra Butter, Feature and BDGA (0-3 items on sale). Closed: Jimmy Jazz, atmos USA, Kicks USA. Details are
  in `tools/store_candidates.txt`.
- "Concepts", "Undefeated" and "Social Status" are ordinary words, so they aren't matched in deal-site headlines.

### `ebe4238` Fake-sale check: a pack-size switch is not a price change
- Swiftwick's Pursuit Crew showed "Original price raised $22 → $110". The store lists one pair and multi-packs as
  variants of one product, and the scan picked a different one between runs.
- An "original" price that more than doubles or halves now counts as a different variant, not inflation. Real
  inflate-then-discount cases run 10-50%, such as Comfrt $108 → $150 and Robert Graham $498 → $598, and are still
  flagged.
- At brand stores, a price more than 2.5× apart also no longer counts as "was cheaper", "price dropped" or "lowest
  recorded". Deal-site headlines keep the drop note, since a price mistake can be 70% off.

### `76cf413` Brands tab: top picks show the fake-sale warning
- Janji's "M's Rover Merino Half-Zip" was $64 on Nov 19 and $76.80 on Nov 26. It was a top pick on Janji's brand card
  with no note, because the picks are built before the price history runs and the warning reached only the deal
  lists. Picks now show "⚠ Was $64 on Nov 19, cheaper than now" (or "Original price raised ...") and sort after the
  clean ones (`history.flag_brand_picks`).
- Every pick now goes through the history check: Kids and "Everyone" picks could fall outside the items checked.
- Context: on 2026-11-27, 12 live brand-store items were priced more than 3% above their tracked low.

### `cf72c56` Refresh every 3 hours for real; "[Resale]" posts get the used-item warning
- **The 3-hour refresh wasn't happening.** GitHub drops most scheduled starts: from Nov 19 to 27, runs came 6 to 14
  hours apart, including 13 hours over Thanksgiving. Changes:
  - The schedule is now tried every hour.
  - The `guard` job skips the run while the live data is under 170 minutes old and was built from the current
    commit. `deals.json` now records the commit it was built from (`"commit"`, its second key, so the guard reads
    only the first 400 bytes).
  - Scrapes still happen at most every ~3 hours, which is the owner's chosen cadence. Hourly scrapes were declined
    (HANDOFF §1), and this doesn't add them.
  - Runs now queue instead of cancelling each other, so an hourly check can't cancel a build in progress.
- Slickdeals "[Resale]" posts get the "Refurbished / used" warning even when they don't say "used".

### `703e5f7` Fixes from an audit of the live data
Owner: "keep trying to fix and improve everything as much as possible and document all prior and future changes".
The audit checked the 2,520 live items for expired deals (none), duplicates (none), dead sources (Hypebeast and
Reddit, both known), price oddities, clothing misreads, store names and the Watching lists.

- **Resale items are no longer counted as markdowns.** Outerknown's used "Iconoclast High Rise Skinny" (product link
  ending `-resale`) showed as 88% off, priced against the new price. Brand-store products whose link, title, type or
  tags say resale, pre-owned, used, Worn Wear or refurbished are skipped (`shopify.RESALE`).
- **Store names for deals that had none.** 141 deals had no store, mostly Hip2Save, TechBargains and 9to5Toys
  headlines that open with the store ("Kohl's Black Friday Doorbusters", "American Eagle Black Friday Sale").
  - A known store or brand at the start of a sale headline is now the store (`scoring.LEAD_STORE_RE`, lists in
    `config.EXTRA_STORES` / `EXTRA_BRANDS`).
  - Retailers count before a dash too ("Amazon - Nike Men's ..."). Brands count only before sale words: "Apple -
    AirPods" is usually sold somewhere else.
  - "Deals at Macy's: Up to 70% off" now reads the store after "at" when a colon follows (29 live headlines).
  - TechBargains' `<vendorname>` field is read as the store. Feeds that link straight to a retailer
    ("https://www.amazon.com/...") take the store from the link (`feeds.store_from_link`).
  - Curly apostrophes ("Kohl’s"), "Woot! Daily Deals", "Bonobos 30% – 40% off" and "J. Crew" are also handled.
  - Result: storeless deals in a test build fell from 212 to 109. Store names feed the Best list's
    one-per-store rule and the Rakuten / card-offer badges.
- **Switch 2 filters:** accessory kits ("21-in-1 Accessories Bundle Kit") moved from Consoles & bundles to
  Accessories, and the bare console ("Nintendo Switch 2 - Black") from Games to Consoles.
- **Sale roundups tab: at most 20 articles from one site.** Lifehacker had 38 of the 120 slots, mostly tech, on a
  clothing-first site (`config.MAX_ARTICLES_PER_SOURCE`).
- **Cookware isn't clothing.** "Quince Ceramic Nonstick Cookware" was in Clothing (Quince is a clothing brand).
  Cookware, nonstick, skillets, dutch ovens and pans are now excluded.
- **Watches get the Accessories type** instead of no garment type.
- **Peloton bottles, straps and apparel are not home-gym gear** (Gym deals → Home gym gear); treadmills and bikes are.
- **"Buy 10 classes, get 10 free" counts as 50% off** and "buy 2, get 1 free" as 33%. Pure Barre's offer had no
  discount badge.
- **This changelog**, with every change since the first commit, and a rule in HANDOFF.md to keep it current.

---

## 2026-11-26

### `3f9d0ad` Gym deals: offers from 28 gyms' own sites, NYC and basketball-court filters
Owner: "look for gym deals, especially ones in NYC", then "find ones with basketball facilities too" (HANDOFF §1).
- `gyms.py` reads 28 gyms' own pages each run (`config.GYMS`) and keeps the membership offer line each one
  advertises. A line needs an occasion (Black Friday, holiday, New Year, "sale ends") and terms ($0 down, % off,
  free month, buy N get N). Deal sites barely post memberships, and news searches found gyms in other states.
- Each gym entry records where its NYC locations and basketball courts are, checked on the gyms' own sites. The card
  shows this on a 📍 line.
  - Courts: Equinox Sports Club NY and East 61st, Life Time Sky, the Y, JCC Manhattan, Manny Cantor Center, Asphalt
    Green BPC, Chelsea Piers Field House, LA Fitness, 24 Hour Fitness.
- Watching tab: "Gym deals", with overlapping filters NYC / Basketball courts / Memberships & classes / Home gym gear.
  It also takes membership and home-gym posts from the deal sites, plus 11 new Slickdeals searches.
- Membership terms ("$0 join fee", "save $180") are not shown as prices, and don't get the "Membership required"
  warning. Gym offers count the gym as the brand (no "Lesser-known brand"), with category Outdoor & Fitness.
- "Ends 11.30" (dotted dates after an end word) is read as an end date. "Join ... by November 30" ends a gym offer.
- Watched deals past the 400 cap now compete for ordinary page slots. Before, the overflow vanished.

### `016f621` Watching badge: same size as the other badges

### `2e77321` Watching filters: counts, sub-filters per item, max price, badge jump
Owner: "can you add filters for these items?"
- Item chips with counts. Picking one adds its own filters (`config.WATCH_SUB`):
  - Detroit gear by team;
  - Switch 2 by consoles & bundles / accessories / games;
  - team-gear sales by league.
- Max-price menu (under $25 / $50 / $100 / $200) on every list.
- A 👀 badge on any card opens the Watching tab filtered to that item.

### `a90238c` Team gear sales: store-wide sales only
Detroit City FC's "47 Brand Oversized DETROIT Crew" was listed as a team-gear sale. For brand-store items the label
now comes only from the team-gear stores' sitewide promos.

### `3ff814e` Watching: Detroit gear and team-gear sales; 9 team-gear and Detroit stores
Owner: "look for any Detroit sports gear deals".
- Deal sites post almost no team-specific gear, so the team-gear stores and Detroit stores are now read directly:
  - team gear: '47, New Era, Ebbets, Charlie Hustle, Sportiqe, Homage, Junk Food;
  - Detroit: Detroit City FC, Ink Detroit.
- "Detroit gear" matches the team name, or team plus league. Not "Detroit" alone (Detroit Axle) or "Tigers" alone
  (LSU).

### `e7e55b7` End dates and timing on cards; Watching tab (Air Force 1, Switch 2); drop frozen feed
Owner: "is there a timeframe on how long the deals are?", "Air Force 1s and Nintendo Switch 2 are big for deals for
me".
- `ends.py` reads end dates from the deal's own words ("Ends 12/1", "through November 30", "today only", "ends Cyber
  Monday"), or DealNews's expiry field minus its "posted + 90 days" filler. This adds a ⏰ badge and an "Ending
  soonest" sort. Deals already over are dropped: 9 were still showing.
- Every card says how long it's been up ("On sale since Nov 20 · 6 days" / "Posted Nov 24 · 2d ago").
- Watching list (`config.WATCH`): Air Force 1s and Switch 2, with a badge and their own tab, always kept on the page.
- Krazy Coupon Lady removed: its feed is a frozen archive.

## 2026-11-25

### `1c7182c` Garment types for model names at shoe and denim brands; hats, bags; titles without markup
Shoe brands → Footwear, denim brands → Bottoms when the product name is a model ("Clae: MORRISON"). Snapbacks,
truckers and bandanas are Accessories. Duffle bags aren't clothing, but duffle coats are. HTML is stripped from
Shopify titles.

### `b83a010` Garment types: ignore the store's name in brand-store titles; bibs, blankets, jewelry
"Kickee Pants: Knot Headband" was tagged Bottoms because of the store name. Garment words now read only the product
part. Dress socks aren't dresses. Ski bibs are bottoms, but baby bibs and swaddles aren't clothing.

### `eecba0a` Page slots: brand stores no longer crowd out feed and non-clothing deals
With 205 stores, brand-store markdowns took all 2,400 slots: non-clothing deals fell from 478 to 91. Now:
- each store keeps its best 8;
- feed deals get first claim on 1,300 slots;
- unused room goes to the other side.

### `ad16573` Expand sources: 69 brand stores, DealNews clothing feeds fixed, ~65 searches, new feeds
- DealNews "Women's" and "Shoes" feeds were returning travel deals. They were replaced, and men's, coats, jeans,
  hoodies, activewear and kids' shoes feeds were added.
- 69 Shopify stores added (205 total).
- New feeds: Dappered, TechBargains, Gear Patrol, The Strategist, Marie Claire, Elle, Vogue.

### `e8fdc23` Brand stores: Black Friday collections win over off-season ones
Oliver Cabell's scan picked "july-sale" in November. Black Friday words now count anywhere in a collection name, and
collections named for another season lose 70 points.

### `95116bf` Anchor clothing false-positive words, garment-type fallback, kids' brands to Kids
- False-positive words now match whole words only. "cruise" had hidden Cruiser shoes, "tire" every "entire", and
  "cat" Cat & Jack.
- Garment type for the 417 clothing items whose title named none. New Swimwear chip.
- Kids' brands' dresses are Kids, not Women's.

## 2026-11-18

### `6281671` Store names for Slickdeals deals, clothing false positives, promo-menu and gender fixes
- Slickdeals store from the outbound link and description: deals with no store fell from 48% to 13%.
- Brand names that are ordinary words (Diesel, Mango, Express) need a garment word. Lysol wipes and a Keurig had
  been in Clothing.
- Filter menus ("20% Off Sale ... 70% Off Sale") are no longer read as promos.

### `f27649d` HANDOFF: note phrase-quoted Slickdeals searches

### `1cb512f` Quote multi-word Slickdeals searches
"free people" returned body wash and cameras. Multi-word searches are now phrase matches.

### `3fedb53` 55 more brand stores, ~40 retailer searches, end-date guard
- Stores verified from CI (136 total).
- Store names that are ordinary words (Cuts, FRAME, MOTHER) aren't matched in headlines.
- Searches for retailers that block scraping.
- Scheduled runs stop after 2027-01-17 (owner's planned end).

### `f58f5b7` tools: probe candidate Shopify stores from CI (probe.yml)

### `e4ce82c` HANDOFF.md for agents + tools/shots.js real-browser check

### `a7c1586` Banner codes: only take a nearby code when it can't belong to a different promo
Steve Madden's code EARLY was shown on the wrong promo.

### `60d8444` Health check: manual test-alert switch

### `d6ab479` Fake-sale detector, promo codes, Card Scout stack hints, health alerts, lighter page
- `history.py` flags an inflated "original" price or a recent lower price.
- `codes.py` adds copy buttons for promo codes.
- `stacks.py` shows Rakuten and card offers from Card Scout.
- `tools/health.py` keeps the self-closing "Site health" issue.
- Page weight roughly halved.

### `7aa7249` Cleanup: structured gender tags, tighter promo text

### `fcf5b14` Fixes from a real-browser look at the live site
Brand thumbnails were ~4 MB and showed blank. Colour and size variants are collapsed. Compact header on phones.

### `a89a70c` Split: Deal Scout is Black Friday deals only; cards moved to card-scout
Also: tab clicks threw an error on a removed state field, and the smoke test now clicks every control.

### `69a7dfe` Men's / Women's / Kids filter across deal tabs and brand sales

### `61005a1` NEW badge = appeared since the previous run

### `24b7239` Best list: one pick per store/brand; soften no-name deals

### `7eeed95` Deeper deal logic: brand-store scanning, explainable quality score, run history
81 Shopify stores, the Deal Quality Score with reasons and warnings, run-to-run memory, more feeds, and CI tests
before deploy.

### `a77b2ad` Deal Scout: Black Friday + credit card deal scraper with GitHub Pages deploy
