#!/usr/bin/env python3
"""
Keep Deal Scout refreshing every hour, around the clock, for free (owner, 2026-12-22: "deal scout keeps failing. We
should make it more recurring and see if we can keep it going for free.. and make it as good as possible").

GitHub's scheduler is best-effort for this repo: scout.yml's hourly cron started runs 3-10 hours apart in December,
and the owner's PC (tools/pc_refresh.py) only helps while it is awake. keeper.yml runs this script in one long job:
  - every CHECK_EVERY_S it reads the live deals.json; once the data is TARGET_AGE_MIN old it starts scout.yml
    (workflow_dispatch: the one event GITHUB_TOKEN is allowed to start), unless a build is already queued or running,
    or one failed in the last RETRY_GAP_MIN (a broken build is retried hourly, not every check);
  - after RUN_FOR_MIN, before GitHub's 6-hour job limit, it starts the next keeper run and exits, so the chain never
    stops. keeper.yml's own hourly cron is only a backstop that restarts a broken chain.
  - Two keepers never run side by side for long: a keeper gives way to an older one that has been running for a few
    minutes (its parent, which is just handing over, excepted).
  - No end date since 2026-12-23 (owner: "keep it going after"; it was 2027-01-17). Setting END_DATE (YYYY-MM-DD) in
    keeper.yml stops it after that day without a successor; "none" = keep going.
  - GitHub turns off a public repo's scheduled workflows after 60 days without commits. The chain itself is started
    by workflow_dispatch and keeps going, but the backstop crons would be lost, so each keeper re-enables a workflow
    GitHub turned off that way (never one the owner turned off).

Free: public repositories don't pay for GitHub Actions minutes on standard runners. The chain holds 1 of the
account's 20 concurrent job slots (the election recording chains that needed them ended Dec 15).

    python tools/keeper.py --once --dry-run      # one check, say what it would do (needs gh and GH_TOKEN)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime, timezone

DATA_URL = "https://pjmerica.github.io/deal-scout/deals.json"
_END = os.environ.get("END_DATE", "none").strip().lower()
END_DATE = None if _END in ("", "none") else date.fromisoformat(_END)
TARGET_AGE_MIN = float(os.environ.get("TARGET_AGE_MIN", "55"))
RETRY_GAP_MIN = float(os.environ.get("RETRY_GAP_MIN", "50"))
CHECK_EVERY_S = int(os.environ.get("CHECK_EVERY_S", "300"))
RUN_FOR_MIN = float(os.environ.get("RUN_FOR_MIN", "345"))
YIELD_AFTER_MIN = 3   # an older keeper counts once it has run this long (a backstop run exits within seconds)
PENDING = {"queued", "in_progress", "waiting", "pending", "requested"}


def log(msg: str, summary: bool = False) -> None:
    line = f"{datetime.now(timezone.utc):%H:%M:%S}  {msg}"
    print(line, flush=True)
    if summary and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"- {line} UTC\n")


def ts(s: str | None) -> datetime | None:
    if not s or s.startswith("0001"):
        return None
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def data_age_min(url: str = DATA_URL) -> float | None:
    """Minutes since the live data was generated, or None if it can't be read. The query string skips the CDN's
    10-minute cache."""
    req = urllib.request.Request(f"{url}?keeper={int(time.time())}",
                                 headers={"Range": "bytes=0-399", "User-Agent": "deal-scout-keeper"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            head = r.read(400).decode("utf-8", "replace")
    except OSError:
        return None
    m = re.search(r'"generated":\s*"([^"]+)"', head)
    if not m:
        return None
    return (datetime.now(timezone.utc) - datetime.fromisoformat(m.group(1))).total_seconds() / 60


def decide(age: float | None, scout_runs: list[dict], now: datetime) -> tuple[bool, str]:
    """Start a scrape? (scout_runs: newest first, from `gh run list --json status,conclusion,createdAt,databaseId`)"""
    if age is not None and age < TARGET_AGE_MIN:
        return False, f"fresh: data is {age:.0f} min old"
    why = "data unreadable" if age is None else f"data is {age:.0f} min old"
    busy = [r for r in scout_runs if r.get("status") in PENDING]
    if busy:
        return False, f"{why}, but build {busy[0].get('databaseId')} is {busy[0]['status']}"
    for r in scout_runs:
        made = ts(r.get("createdAt"))
        if r.get("conclusion") == "failure" and made and (now - made).total_seconds() < RETRY_GAP_MIN * 60:
            mins = (now - made).total_seconds() / 60
            return False, f"{why}, but build {r.get('databaseId')} failed {mins:.0f} min ago (retry after {RETRY_GAP_MIN:.0f})"
    return True, why


def older_keeper(me: int, parent: int | None, keepers: list[dict], now: datetime) -> int | None:
    """The run id of an older keeper this one should give way to, if any."""
    for k in keepers:
        kid = k.get("databaseId")
        if not kid or kid in (me, parent) or kid > me or k.get("status") != "in_progress":
            continue
        started = ts(k.get("startedAt")) or ts(k.get("createdAt"))
        if started and (now - started).total_seconds() >= YIELD_AFTER_MIN * 60:
            return kid
    return None


def gh(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, timeout=90)


def gh_json(*args: str) -> list[dict]:
    r = gh(*args)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return json.loads(r.stdout or "[]")


def reenable_inactive(repo: str, workflows: list[dict], dry_run: bool = False) -> list[str]:
    """Turn back on the workflows GitHub turned off for inactivity; one the owner turned off stays off."""
    done = []
    for w in workflows:
        if w.get("state") == "disabled_inactivity":
            name = os.path.basename(w.get("path", "")) or w.get("name", "")
            if dry_run or gh("workflow", "enable", name, "--repo", repo).returncode == 0:
                done.append(name)
    return done


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true", help="one check, no loop, no hand-off")
    ap.add_argument("--dry-run", action="store_true", help="start nothing")
    a = ap.parse_args()
    repo = os.environ.get("GITHUB_REPOSITORY", "pjmerica/deal-scout")
    me = int(os.environ.get("GITHUB_RUN_ID") or 0)
    parent = int(os.environ["PARENT"]) if os.environ.get("PARENT", "").isdigit() else None
    began = time.time()
    try:
        flows = json.loads(gh("api", f"repos/{repo}/actions/workflows", "--jq", ".workflows").stdout or "[]")
        back = reenable_inactive(repo, flows, a.dry_run)
        if back:
            log(f"re-enabled after GitHub's 60-day inactivity switch-off: {', '.join(back)}", summary=True)
    except Exception as ex:  # noqa: BLE001
        log(f"could not check the workflows' state: {ex}")
    log(f"keeper run {me} (parent {parent}); scrape when data is {TARGET_AGE_MIN:.0f}+ min old; "
        f"hand off after {RUN_FOR_MIN:.0f} min", summary=True)
    while True:
        now = datetime.now(timezone.utc)
        if END_DATE and now.date() > END_DATE:
            log(f"past the planned end ({END_DATE}): stopping, no successor", summary=True)
            return 0
        try:
            if me:
                keepers = gh_json("run", "list", "--repo", repo, "--workflow", "keeper.yml", "--limit", "20",
                                  "--json", "databaseId,status,startedAt,createdAt")
                other = older_keeper(me, parent, keepers, now)
                if other:
                    log(f"keeper run {other} is already running: this one stops", summary=True)
                    return 0
            runs = gh_json("run", "list", "--repo", repo, "--workflow", "scout.yml", "--limit", "10",
                           "--json", "databaseId,status,conclusion,createdAt")
            start, why = decide(data_age_min(), runs, now)
            if start and not a.dry_run:
                r = gh("workflow", "run", "scout.yml", "--repo", repo)
                log(f"{why}: started scout.yml" if r.returncode == 0
                    else f"{why}: could not start scout.yml: {(r.stderr or r.stdout).strip()[:200]}", summary=True)
            else:
                log(("would start scout.yml: " if start else "") + why, summary=start)
        except Exception as ex:  # noqa: BLE001 - a hiccup must never end the chain
            log(f"check failed, trying again next time: {ex}")
        if a.once:
            return 0
        if time.time() - began + CHECK_EVERY_S > RUN_FOR_MIN * 60:
            break
        time.sleep(CHECK_EVERY_S)
    if a.dry_run:
        log("would hand off to a new keeper run (dry run)")
        return 0
    for attempt in range(5):
        r = gh("workflow", "run", "keeper.yml", "--repo", repo, "-f", f"parent={me}")
        if r.returncode == 0:
            log("handed off to a new keeper run", summary=True)
            return 0
        log(f"hand-off failed ({(r.stderr or r.stdout).strip()[:200]}), retrying")
        time.sleep(30)
    log("hand-off failed 5 times: the hourly backstop cron restarts the chain", summary=True)
    return 1


if __name__ == "__main__":
    sys.exit(main())
