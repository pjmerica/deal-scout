#!/usr/bin/env python3
"""
Drop the deals the smoke test blamed for a page failure, so a scheduled build can still go live (2026-12-22).

`node tests/smoke.js site/index.html --find-bad quarantine.json` writes the culprits ([{list, index, title, link, ...}],
indexes into deals.json's "items" / "brand_sales") and exits 3. This script removes them from site/deals.json, the
page's embedded copy (site/index.html) and site/deals.csv, then scout.yml runs the smoke test again on the result.
tools/health.py reports what was dropped. quarantine.json stays outside site/ (it is not published).

    python tools/quarantine.py quarantine.json [--site path/to/site]
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
LISTS = ("items", "brand_sales")


def drop(data: dict, bad: list[dict]) -> dict:
    """The page data without the blamed entries; counts follow the items removed."""
    gone = {(b["list"], b["index"]) for b in bad if b.get("list") in LISTS}
    out = dict(data)
    for name in LISTS:
        out[name] = [x for i, x in enumerate(data.get(name) or []) if (name, i) not in gone]
    removed = [data["items"][i] for (name, i) in gone if name == "items" and i < len(data.get("items") or [])]
    c = dict(out.get("counts") or {})
    for key, test in (("total", lambda x: True), ("deals", lambda x: x.get("kind", "deal") == "deal"),
                      ("clothing", lambda x: x.get("is_clothing") and x.get("kind", "deal") == "deal")):
        if key in c:
            c[key] -= sum(1 for x in removed if test(x))
    if "brands" in c:
        c["brands"] = len(out["brand_sales"])
    c["quarantined"] = len(gone)
    out["counts"] = c
    return out


def page_with(page: str, data: dict) -> str:
    """index.html with its embedded data replaced (same encoding as deal_scout.write_outputs)."""
    start = page.index("const DATA = ")
    end = page.index("\n", start)
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return page[:start] + "const DATA = " + payload + ";" + page[end:]


def main() -> int:
    global SITE
    if "--site" in sys.argv:  # another built site folder (local checks)
        SITE = Path(sys.argv[sys.argv.index("--site") + 1])
    bad = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    data = json.loads((SITE / "deals.json").read_text(encoding="utf-8"))
    new = drop(data, bad)
    (SITE / "deals.json").write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    page = (SITE / "index.html").read_text(encoding="utf-8")
    (SITE / "index.html").write_text(page_with(page, new), encoding="utf-8")
    csv_path = SITE / "deals.csv"
    if csv_path.exists():
        titles = {b.get("title") for b in bad if b.get("list") == "items"}
        with open(csv_path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        if rows:
            ti = rows[0].index("title") if "title" in rows[0] else None
            keep = [rows[0]] + [r for r in rows[1:] if ti is None or r[ti] not in titles]
            with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
                csv.writer(f).writerows(keep)
    for b in bad:
        print(f"quarantined {b['list']}[{b['index']}]: {b.get('title', '')[:90]} | {b.get('link', '')[:90]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
