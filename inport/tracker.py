"""Remembers what was in port between runs, to spot arrivals and departures.

Every fresh vessel is tracked, and each one carries displayed = 1 or 0. The
display only uses displayed = 1; the CSV log records everything with the flag,
so the hidden vessels' history is kept too.

Rules:
- A ship that wasn't there last run is ARRIVED (except on the very first run,
  which just records a baseline).
- A ship missing for DEPARTURE_MISSES runs in a row is DEPARTED. Waiting for two
  misses avoids false departures when one update simply didn't hear a ship.
- The tags stay on for RECENT_HOURS.
"""

import csv
import json
import os
from datetime import datetime, timedelta, timezone

from .models import Vessel, parse_time

CSV_HEADER = ["time_utc", "event", "displayed", "mmsi", "imo", "name", "type", "length_m",
              "beam_m", "draught_m", "flag", "destination"]


def _iso(dt):
    return dt.isoformat() if dt else None


class Tracker:
    def __init__(self, path, recent_hours=24, departure_misses=2):
        self.path = path
        self.recent = timedelta(hours=recent_hours)
        self.departure_misses = departure_misses
        self.events = []
        self.state = {"initialized": False, "last_run": None, "vessels": {}, "departed": {}}
        if os.path.exists(path):
            with open(path) as f:
                self.state = json.load(f)

    def update(self, current, now=None, displayed=None):
        """current: every fresh vessel. displayed: MMSIs that go on screen (default: all)."""
        now = now or datetime.now(timezone.utc)
        first_run = not self.state["initialized"]
        vessels = self.state["vessels"]
        departed = self.state["departed"]
        current_ids = set()
        self.events = []  # (event, Vessel, time, displayed) for this run, for the CSV log

        for v in current:
            key = str(v.mmsi)
            flag = 1 if displayed is None or v.mmsi in displayed else 0
            current_ids.add(key)
            entry = vessels.get(key)
            if entry is None:
                entry = {"first_seen": _iso(now), "arrived_at": None if first_run else _iso(now)}
                departed.pop(key, None)  # it came back
                if not first_run:
                    self.events.append(("ARRIVED", v, now, flag))
            entry.update({"vessel": v.to_dict(), "last_seen": _iso(now), "missed": 0,
                          "displayed": flag})
            vessels[key] = entry

        for key in list(vessels):
            if key in current_ids:
                continue
            entry = vessels[key]
            entry["missed"] = entry.get("missed", 0) + 1
            if entry["missed"] >= self.departure_misses:
                # Departure time = the last run it was actually seen.
                flag = entry.get("displayed", 1)
                departed[key] = {"vessel": entry["vessel"], "departed_at": entry["last_seen"],
                                 "displayed": flag}
                self.events.append(("DEPARTED", Vessel.from_dict(entry["vessel"]),
                                    parse_time(entry["last_seen"]), flag))
                del vessels[key]

        cutoff = now - self.recent
        for key in list(departed):
            if parse_time(departed[key]["departed_at"]) < cutoff:
                del departed[key]

        self.state["initialized"] = True
        self.state["last_run"] = _iso(now)
        return self.summary(now)

    def summary(self, now=None):
        """What the display needs: displayed = 1 vessels only."""
        now = now or datetime.now(timezone.utc)
        cutoff = now - self.recent
        in_port, arrivals = [], []
        tracked = len(self.state["vessels"])
        for entry in self.state["vessels"].values():
            if not entry.get("displayed", 1) or entry.get("missed", 0) > 0:
                continue  # hidden, or possibly gone and not yet confirmed
            v = Vessel.from_dict(entry["vessel"])
            arrived = parse_time(entry.get("arrived_at"))
            recent_arrival = arrived is not None and arrived >= cutoff
            in_port.append({"vessel": v, "arrived_at": arrived if recent_arrival else None})
            if recent_arrival:
                arrivals.append(v)
        departures = [
            {"vessel": Vessel.from_dict(d["vessel"]), "departed_at": parse_time(d["departed_at"])}
            for d in self.state["departed"].values() if d.get("displayed", 1)
        ]
        in_port.sort(key=lambda r: -(r["vessel"].length or 0))
        departures.sort(key=lambda r: r["departed_at"], reverse=True)
        return {"in_port": in_port, "arrivals": arrivals, "departures": departures,
                "tracked": tracked}

    def log_events(self, path):
        """Append this run's arrivals/departures (all vessels, with the displayed flag)."""
        if not self.events:
            return
        new_file = not os.path.exists(path)
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a", newline="") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(CSV_HEADER)
            for event, v, when, flag in self.events:
                w.writerow([_iso(when), event, flag, v.mmsi, v.imo or "", v.name, v.type_name,
                            v.length or "", v.beam or "", v.draught or "", v.flag, v.destination])

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.state, f, indent=2)
        os.replace(tmp, self.path)  # atomic, so a power cut can't corrupt it
