# Deal Scout archive

Every deal that came off the Deal Scout page (https://pjmerica.github.io/deal-scout/), kept as a benchmark for future
sales. The owner asked for it on 2026-12-10: "drop anything where the stated date has passed or expiration. We can
archive the deals to use as benchmarks".

This branch is written only by the `archive` and `final-snapshot` jobs in `.github/workflows/scout.yml` on `main`.
The code that builds the records is `archive.py` on `main`. Record files are added, never rewritten or deleted (only
this README is edited), and the branch is protected against force-pushes and deletion.

## Layout

| Path | What |
|---|---|
| `deals/YYYY-MM/YYYY-MM-DDTHHMMZ.jsonl` | One file per site build (UTC time of the build). One JSON record per line: the deals and brand promos that came off the page in that build. |
| `backfill/history-2026-12-10.json` | Deal Scout's price memory as of the archive's start (Nov 18 to Dec 10, 2026, 88 builds, 34,555 deals). It has prices but no titles; see below. |
| `backfill/deals-2026-12-10.json` | The live page at 03:33 UTC Dec 10, 2026 (2,469 items), the last page before archiving began. |
| `final/` | The last live page and history, saved once when the site stops (the first scheduled run after 2027-01-17). |

Read all the records with, for example:

```python
import json, glob
recs = [json.loads(l) for f in sorted(glob.glob("deals/*/*.jsonl")) for l in open(f, encoding="utf-8")]
```

## Deal records (`"type": "deal"`)

A deal is archived once each time it leaves the page. If it comes back and leaves again, there is a second record, so
use `key` to group them.

| Field | Meaning |
|---|---|
| `reason` | Why it left. `ended`: its stated end date passed (from the deal's words, DealNews's expiry, a gym page or a brand banner). `expired`: its title marked it expired ("(Expired) ..."). `delisted`: no longer in any feed or brand-store sale (sold out, expired at the source, or scrolled out of the feeds; about two-thirds of deals leave the feeds within a day). `off_page`: still listed but ranked off the page. |
| `archived` | When this record was written (UTC, to the minute). |
| `last_seen` | When the page that last showed the deal was built (UTC). |
| `ended` | The end date that passed (for `ended`). |
| `key` | Deal Scout's identity for the deal: `sd:<id>` is the Slickdeals thread `https://slickdeals.net/f/<id>`; `<domain>:<id>` is a brand-store product; `gym:<host>` a gym page; otherwise the normalized link. |
| `title`, `store`, `brands`, `link`, `source`, `sources`, `image`, `summary` | The deal as the page showed it. |
| `price`, `orig_price`, `pct_off`, `saved` | The last price shown, the "original" price, the effective discount (stacked codes compounded, "up to" discounted) and dollars saved. |
| `min_price`, `price_series` | The lowest price Deal Scout recorded and its price changes (`[time, price]`, last 30 changes), when it has them. |
| `category`, `is_clothing`, `clothing_tags`, `gender`, `watch`, `watch_tags` | How Deal Scout classified it. |
| `score`, `tier`, `reasons`, `warnings`, `votes`, `codes`, `price_note`, `where`, `first_seen`, `expires`, `flags` | The quality score and its reasons, amber warnings, Slickdeals votes, promo codes, Deal Scout's price note, gym locations, when it was first seen, its end date if known, and internal flags. |

Fields with empty or default values are left out, as on the page.

## Brand promo records (`"type": "promo"`)

A brand's homepage promo banner, archived when it `ended` (its stated date passed while the banner stayed up), was
`replaced` by another promo, or was `removed` (the banner came down while the store was still readable). Fields:
`store`, `domain`, `url`, `text`, `first_seen`, `last_seen`, `ended`, `pct`, `code`. The store's individual sale items
are archived as deal records. `last_seen` is the time of the last page that showed the promo. It is left out when that
isn't known (from the second file on).

## Known issues

- **The first file's promos** (`deals/2026-12/2026-12-10T1539Z.jsonl`): before the archive, Deal Scout never noted when
  a banner came down. So that first run also archived every banner that had come down or changed since Nov 18: 114 of
  its 115 `removed` and 4 of its 9 `replaced` promo records. All of them got `last_seen` 2026-12-10T03:33, which is wrong
  for those 118. They were last seen at some build between `first_seen` and then. The previous page
  (`backfill/deals-2026-12-10.json`, `brand_sales`) shows which promos were really up at 03:33. Its deal records are
  not affected. Records are never rewritten, so the file stays as written.

## The backfill history

`items` maps each deal key (as above) to `first`/`last` seen, `price` (last), `min`, `pct` (largest discount seen),
`orig` (first "original" price) and `series` (price changes). There are no titles. Slickdeals keys give the thread URL;
for other links the key is the link. `promos` maps each brand domain to its promo text and when it was first seen.
`runs` lists every build's time.
