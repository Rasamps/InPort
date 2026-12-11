#!/usr/bin/env python3
"""Fetch the ships in Halifax Harbour, update arrivals/departures, and write the display list.

Usage:
    python3 collect.py              # normal run (do this hourly)
    python3 collect.py --all        # every tracked vessel, marked shown / hidden
    python3 collect.py --dry-run    # don't update the saved state
    python3 collect.py --fixture tests/fixtures/halifax_sample.json   # offline test
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from inport import config as cfg
from inport.filters import is_fresh, is_displayed
from inport.sources import make_source, SourceError
from inport.tracker import Tracker


def fmt_dims(v):
    if v.length and v.beam:
        return f"{v.length:.0f}x{v.beam:.0f}m"
    if v.length:
        return f"{v.length:.0f}m"
    return "-"


def print_table(rows, departures):
    print(f"\n{'NAME':<24} {'TYPE':<26} {'SIZE':<10} {'FLAG':<4} {'STATUS':<11} {'DEST':<16} TAG")
    print("-" * 100)
    for r in rows:
        v = r["vessel"]
        tag = r.get("tag") or ("ARRIVED" if r.get("arrived_at") else "")
        print(f"{v.display_name[:24]:<24} {v.type_name[:26]:<26} {fmt_dims(v):<10} "
              f"{v.flag[:4]:<4} {v.status_name[:11]:<11} {v.destination[:16]:<16} {tag}")
    for d in departures:
        v = d["vessel"]
        print(f"{v.display_name[:24]:<24} {v.type_name[:26]:<26} {fmt_dims(v):<10} "
              f"{v.flag[:4]:<4} {'—':<11} {v.destination[:16]:<16} DEPARTED")
    print(f"\n{len(rows)} shown, {len(departures)} departed in the last {cfg.RECENT_HOURS}h\n")


def write_display(summary, path, now):
    """The list the e-ink renderer cycles through."""
    cards = []
    for r in summary["in_port"]:
        v = r["vessel"]
        cards.append({**v.to_dict(), "type_name": v.type_name, "status_name": v.status_name,
                      "tag": "ARRIVED" if r["arrived_at"] else None,
                      "tag_time": r["arrived_at"].isoformat() if r["arrived_at"] else None})
    for d in summary["departures"]:
        v = d["vessel"]
        cards.append({**v.to_dict(), "type_name": v.type_name, "status_name": "Departed",
                      "tag": "DEPARTED", "tag_time": d["departed_at"].isoformat()})
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump({"updated": now.isoformat(), "cards": cards}, f, indent=2)


def main():
    ap = argparse.ArgumentParser(description="InPort collector")
    ap.add_argument("--all", action="store_true", help="ignore filters, list everything")
    ap.add_argument("--dry-run", action="store_true", help="don't save tracker state")
    ap.add_argument("--fixture", help="read a saved API response instead of the network")
    args = ap.parse_args()

    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    now = datetime.now(timezone.utc)
    source = make_source(cfg, args.fixture)

    try:
        vessels = source.fetch()
    except SourceError as e:
        # Keep showing the last good list rather than blanking the display.
        print(f"[{now:%Y-%m-%d %H:%M}Z] fetch failed, keeping previous data: {e}", file=sys.stderr)
        return 1

    # Staleness is judged against now; for a saved file, against its newest message.
    ref_time = now
    if args.fixture:
        ref_time = max((v.seen for v in vessels if v.seen), default=now)
        now = ref_time
    fresh = [v for v in vessels if is_fresh(v, cfg, ref_time)]
    displayed = {v.mmsi for v in fresh if is_displayed(v, cfg)}
    print(f"[{now:%Y-%m-%d %H:%M}Z] {source.name}: {len(vessels)} in box, "
          f"{len(fresh)} heard in the last {cfg.MAX_AGE_HOURS}h (tracked), {len(displayed)} displayed")

    if args.all:
        rows = [{"vessel": v, "tag": "shown" if v.mmsi in displayed else "hidden"}
                for v in sorted(fresh, key=lambda v: -(v.length or 0))]
        print_table(rows, [])
        return 0

    tracker = Tracker(cfg.STATE_FILE, cfg.RECENT_HOURS, cfg.DEPARTURE_MISSES)
    summary = tracker.update(fresh, now, displayed)
    print_table(summary["in_port"], summary["departures"])

    if not args.dry_run:
        tracker.save()
        tracker.log_events(cfg.EVENTS_FILE)
        write_display(summary, cfg.DISPLAY_FILE, now)
    return 0


if __name__ == "__main__":
    sys.exit(main())
