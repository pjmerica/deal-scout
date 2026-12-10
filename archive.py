"""
The deal archive (owner, 2026-12-10: "drop anything where the stated date has passed or expiration. We can archive
the deals to use as benchmarks").

Every deal the site showed is archived once when it comes off the page, with the reason:
  ended      its stated end date passed (the deal's own words, DealNews's expiry, a gym page, a brand banner)
  expired    marked expired in its title ("(Expired) Apple - 11-inch iPad Air ...")
  delisted   no longer in any feed or brand-store sale (sold out, expired at the source, or scrolled out of
             the feeds). Two-thirds of deals leave the feeds within a day (HANDOFF §8b).
  off_page   still listed but ranked off the page. If it comes back and leaves again, it is archived again.
Brand homepage promos are archived when they end, are replaced by another promo, or come down.

How: each run compares the previous page (the live deals.json in CI; locally site/deals.json before it is
overwritten) with this run's page and writes the records to archive_out/records.jsonl. CI's `archive` job
(.github/workflows/scout.yml) commits that file to the `archive` branch after the deploy succeeds. Nothing on that
branch is rewritten or deleted; its README.md lists the fields.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from feeds import fetch, normalize_link, strip_tracking
from history import key_for
from models import NOW, Item

DEFAULT_URL = "https://pjmerica.github.io/deal-scout/deals.json"
# page fields not worth keeping: per-run display state
SKIP = {"is_new", "age_days", "hk", "stack"}


def load_previous(local: Path) -> dict | None:
    """The page the previous run published: the live deals.json in CI, else the local one (read before this run
    overwrites it). None if it can't be read; then nothing is archived this run (health.py notes it)."""
    raw = None
    if os.environ.get("GITHUB_ACTIONS") or not local.exists():
        raw = fetch(os.environ.get("ARCHIVE_PREV_URL", DEFAULT_URL), retries=1)
    elif local.exists():
        raw = local.read_bytes()
    try:
        d = json.loads(raw) if raw else None
    except ValueError:
        return None
    return d if isinstance(d, dict) and isinstance(d.get("items"), list) and d.get("generated") else None


def page_link_key(link: str) -> str:
    return normalize_link(link)[:200]


def key_of(d: dict) -> str:
    """Identity of a page item: its history key (deal_scout.slim adds "hk" when it isn't the link), else its link."""
    return d.get("hk") or page_link_key(d.get("link", ""))


def history_key_guess(link: str) -> str:
    """For pages published before "hk": the history key of a Slickdeals thread (sd:<id>) or a brand-store product
    (<domain>:<handle>, shopify._product_item) from its link. Used only to look up the price history."""
    p = urlsplit(link)
    m = re.match(r"/f/(\d+)", p.path) if p.netloc.endswith("slickdeals.net") else None
    if m:
        return f"sd:{m.group(1)}"
    m = re.match(r"/products/([^/?#]+)", p.path)
    return f"{p.netloc}:{m.group(1)}" if m else ""


def ids_of(it: Item) -> set[str]:
    """Every identity a current item can be matched by: its history key and its page link (pages published before
    "hk" existed only have the link)."""
    return {key_for(it), page_link_key(strip_tracking(it.link))}


def departures(prev: dict | None, items: list[Item], keep: list[Item], dropped: list, hist: dict) -> list[dict]:
    """Records for the deals on the previous page that aren't on this one."""
    if not prev:
        return []
    page_ids = set().union(*(ids_of(i) for i in keep)) if keep else set()
    live_ids = set().union(*(ids_of(i) for i in items)) if items else set()
    why = {}
    for it, reason, end in dropped:
        for k in ids_of(it):
            why[k] = (reason, end)
    now16 = NOW.isoformat()[:16]
    last_seen = prev["generated"][:16]
    out = []
    for d in prev["items"]:
        if d.get("kind") != "deal":
            continue  # Sale roundups are articles, not deals
        k = key_of(d)
        # a page from before "hk": also match by the key read from the link (a Slickdeals thread keeps its id when an
        # editor retitles it, and the link's slug changes with the title)
        guess = "" if d.get("hk") else history_key_guess(d.get("link", ""))
        ks = {k, guess} - {""}
        if ks & page_ids:
            continue
        hit = next((x for x in ks if x in why), None)
        if hit:
            reason, end = why[hit]
        elif d.get("expires") and d["expires"][:16] < now16:
            reason, end = "ended", d["expires"]
        elif ks & live_ids:
            reason, end = "off_page", ""
        else:
            reason, end = "delisted", ""
        H = hist.get("items", {})
        if guess and k not in H and guess in H:
            k = guess
        rec = {"type": "deal", "reason": reason, "archived": now16, "last_seen": last_seen, "key": k}
        if end:
            rec["ended"] = end[:16]
        rec.update({f: v for f, v in d.items() if f not in SKIP})
        h = H.get(k)
        if h:  # Deal Scout's own price record for it: lowest price and the price series (one point per change)
            rec["min_price"] = h.get("min")
            if h.get("series"):
                rec["price_series"] = h["series"]
        out.append(rec)
    return out


def promos(hist: dict, summaries: list[dict], prev: dict | None = None) -> list[dict]:
    """Records for brand homepage promos that ended, were replaced or came down. Call BEFORE history.apply_promos,
    which overwrites a replaced promo. Marks hist["promos"] so each promo is archived once.
    `last_seen` is the previous page's time when that page showed the promo, and left out when it didn't: the first
    archive run (2026-12-10T1539Z) also caught up on banners that had come down since Nov 18, and gave them all the
    previous build's time."""
    P = hist.setdefault("promos", {})
    shown = {s.get("domain"): s.get("promo") for s in (prev or {}).get("brand_sales", [])}
    prev_time = (prev or {}).get("generated", "")[:16]
    now16 = NOW.isoformat()[:16]
    out = []

    def seen_last(dom, text):
        return prev_time if shown.get(dom) == text else None

    def rec(s, text, first, reason, **extra):
        r = {"type": "promo", "reason": reason, "archived": now16, "store": s["store"], "domain": s["domain"],
             "url": s.get("url", ""), "text": text, "first_seen": (first or "")[:16]}
        r.update({k: v for k, v in extra.items() if v not in (None, "")})
        out.append(r)

    for s in summaries:
        dom = s["domain"]
        h = P.get(dom)
        live_old = h and not h.get("ended") and not h.get("gone")
        ended = s.get("promo_ended")
        if ended:
            if h and h.get("text") == ended["text"] and h.get("ended"):
                continue  # still up, already archived
            same = h and h.get("text") == ended["text"]
            if live_old and not same:
                rec(s, h["text"], h.get("first"), "replaced", last_seen=seen_last(dom, h["text"]))
            first = h.get("first") if same else None
            rec(s, ended["text"], first, "ended", ended=ended["ends"], pct=ended.get("pct"), code=ended.get("code"),
                last_seen=now16)
            P[dom] = {"text": ended["text"], "first": first or NOW.isoformat(), "ended": ended["ends"]}
        elif s.get("promo"):
            if live_old and h.get("text") != s["promo"]:
                rec(s, h["text"], h.get("first"), "replaced", last_seen=seen_last(dom, h["text"]))
            elif h and h.get("gone") and h.get("text") == s["promo"]:
                h.pop("gone")  # the same banner came back: not new (history.apply_promos keeps its first-seen time)
        elif s.get("scanned") and live_old:
            rec(s, h["text"], h.get("first"), "removed", last_seen=seen_last(dom, h["text"]))
            h["gone"] = now16
    return out


def write(records: list[dict], out_dir: Path, prev: dict | None) -> None:
    """archive_out/records.jsonl (one record per line) and meta.json for CI's archive job."""
    out_dir.mkdir(exist_ok=True)
    with open(out_dir / "records.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    meta = {"generated": NOW.isoformat(), "previous_page": prev["generated"] if prev else None,
            "records": len(records), "by_reason": {}}
    for r in records:
        k = f"{r['type']}:{r['reason']}"
        meta["by_reason"][k] = meta["by_reason"].get(k, 0) + 1
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
