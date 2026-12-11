"""Run with:  python3 -m unittest discover tests"""

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from inport import config as cfg
from inport.ais_codes import ship_type_name
from inport.filters import filter_vessels
from inport.models import Vessel
from inport.sources import FixtureSource
from inport.sources.openwaters import OpenWatersSource
from inport.tracker import Tracker

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "halifax_2026-12-04.json")
FIXTURE_TIME = datetime(2026, 12, 4, 3, 16, tzinfo=timezone.utc)


def ship(mmsi, name="SHIP", type_code=70, length=150):
    return Vessel(mmsi=mmsi, name=name, type_code=type_code, length=length, sog=0, nav_status=5)


class TestParsing(unittest.TestCase):
    def test_fixture_parses(self):
        vessels = FixtureSource(FIXTURE).fetch()
        self.assertEqual(len(vessels), 67)
        sail = next(v for v in vessels if v.mmsi == 215809000)
        self.assertEqual(sail.name, "ATLANTIC SAIL")
        self.assertEqual(sail.flag, "MT")
        self.assertEqual(sail.length, 296)
        self.assertAlmostEqual(sail.lat, 44.66753666666667)
        self.assertEqual(sail.status_name, "Moored")

    def test_type_names(self):
        self.assertEqual(ship_type_name(74), "Cargo (hazardous cat. D)")
        self.assertEqual(ship_type_name(70), "Cargo")
        self.assertEqual(ship_type_name(52), "Tug")
        self.assertEqual(ship_type_name(0), "Unknown type")

    def test_url_puts_latitude_first(self):
        src = OpenWatersSource(cfg.BBOX, cfg.OPENWATERS_URL, max_age="6h")
        self.assertIn("bbox=44.44,-63.7,44.74,-63.42", src.build_url())

    def test_destination_cleanup(self):
        by_name = {v.name: v for v in FixtureSource(FIXTURE).fetch()}
        self.assertEqual(by_name["GLENEVIS"].destination, "HALIFAX")
        self.assertEqual(by_name["ARGYROULA GS"].destination, "CAHAL")
        self.assertEqual(by_name["CAPER"].callsign, "")


class TestDisplayText(unittest.TestCase):
    def test_destinations(self):
        from inport.names import destination_text
        self.assertEqual(destination_text("CA HAL>GB LIV"), "Halifax \u2192 Liverpool")
        self.assertEqual(destination_text("CAHAL"), "Halifax")
        self.assertEqual(destination_text("BEDFORD BASIN"), "Bedford Basin")
        self.assertEqual(destination_text("CADAR"), "CADAR")  # unknown code shown as-is

    def test_eta(self):
        from inport.render import fmt_eta
        now = datetime(2026, 12, 4, 3, 16, tzinfo=timezone.utc)
        self.assertEqual(fmt_eta("12-10 20:30", now), "10 Dec 20:30 UTC")
        self.assertEqual(fmt_eta("11-03 17:00", now), "")      # a month old: hidden
        self.assertEqual(fmt_eta("01-05 08:00", now), "5 Jan 08:00 UTC")  # next year
        self.assertEqual(fmt_eta("00-00 24:60", now), "")

    def test_halifax_time_fallback(self):
        from inport import localtime
        saved, localtime._HALIFAX = localtime._HALIFAX, None   # simulate Windows w/o tzdata
        try:
            self.assertEqual(localtime.fmt_time(datetime(2026, 12, 4, 3, 16, tzinfo=timezone.utc)), "23:16 AST")
            self.assertEqual(localtime.fmt_time(datetime(2026, 7, 4, 3, 16, tzinfo=timezone.utc)), "00:16 ADT")
        finally:
            localtime._HALIFAX = saved

    def test_screens_render(self):
        from inport.render import build_screens, PALETTE
        cards = [{"mmsi": 1, "name": "TEST SHIP", "type_name": "Cargo", "length": 200, "beam": 30,
                  "to_stern": 40, "to_port": 10, "status_name": "Moored", "flag": "MT"}]
        screens = build_screens({"updated": "2026-12-04T03:16:00+00:00", "cards": cards})
        self.assertEqual(len(screens), 2)
        for _, img in screens:
            self.assertEqual(img.size, (800, 480))
            self.assertTrue({c for _, c in img.getcolors(10000)} <= set(PALETTE))


class TestFilters(unittest.TestCase):
    def test_sample_keeps_only_big_commercial_ships(self):
        kept = {v.name for v in filter_vessels(FixtureSource(FIXTURE).fetch(), cfg, FIXTURE_TIME)}
        self.assertEqual(kept, {"ATLANTIC SAIL", "ARGYROULA GS", "KIVALLIQ W."})

    def test_stale_ships_dropped(self):
        old = ship(9, "GHOST")
        old.seen = FIXTURE_TIME - timedelta(hours=7)
        self.assertEqual(filter_vessels([old], cfg, FIXTURE_TIME), [])
        old.seen = FIXTURE_TIME - timedelta(hours=2)
        self.assertEqual(len(filter_vessels([old], cfg, FIXTURE_TIME)), 1)

    def test_small_boat_without_length_dropped(self):
        self.assertEqual(filter_vessels([ship(3, type_code=60, length=None)], cfg), [])
        self.assertEqual(len(filter_vessels([ship(4, type_code=70, length=None)], cfg)), 1)

    def test_unknown_type_big_ship_kept(self):
        self.assertEqual(len(filter_vessels([ship(1, type_code=0, length=200)], cfg)), 1)
        self.assertEqual(len(filter_vessels([ship(2, type_code=0, length=60)], cfg)), 0)


class TestTracker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "state.json")
        self.t0 = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)

    def run_at(self, hours, ships):
        tracker = Tracker(self.path, recent_hours=24, departure_misses=2)
        summary = tracker.update(ships, self.t0 + timedelta(hours=hours))
        tracker.save()  # reload from disk each run, like the real hourly job
        return summary

    def test_first_run_is_baseline_not_arrivals(self):
        s = self.run_at(0, [ship(1), ship(2)])
        self.assertEqual(len(s["in_port"]), 2)
        self.assertEqual(s["arrivals"], [])

    def test_new_ship_is_arrival(self):
        self.run_at(0, [ship(1)])
        s = self.run_at(1, [ship(1), ship(2, "NEW")])
        self.assertEqual([v.name for v in s["arrivals"]], ["NEW"])

    def test_departure_needs_two_misses(self):
        self.run_at(0, [ship(1), ship(2, "LEAVER")])
        s = self.run_at(1, [ship(1)])          # missed once: hidden, not departed yet
        self.assertEqual(s["departures"], [])
        self.assertEqual(len(s["in_port"]), 1)
        s = self.run_at(2, [ship(1)])          # missed twice: departed
        self.assertEqual([d["vessel"].name for d in s["departures"]], ["LEAVER"])
        self.assertEqual(s["departures"][0]["departed_at"], self.t0)  # last time it was seen

    def test_one_missed_update_is_forgiven(self):
        self.run_at(0, [ship(1), ship(2, "FLAKY")])
        self.run_at(1, [ship(1)])
        s = self.run_at(2, [ship(1), ship(2, "FLAKY")])
        self.assertEqual(s["departures"], [])
        self.assertEqual(s["arrivals"], [])    # not a new arrival either
        self.assertEqual(len(s["in_port"]), 2)

    def test_event_log(self):
        self.run_at(0, [ship(1), ship(2, "LEAVER")])
        tracker = Tracker(self.path, 24, 2)
        tracker.update([ship(1), ship(3, "NEWCOMER")], self.t0 + timedelta(hours=1))
        tracker.save()
        tracker = Tracker(self.path, 24, 2)
        tracker.update([ship(1), ship(3, "NEWCOMER")], self.t0 + timedelta(hours=2))
        log = os.path.join(self.tmp, "events.csv")
        tracker.log_events(log)
        rows = open(log).read().splitlines()
        self.assertTrue(rows[0].startswith("time_utc,event,displayed"))
        self.assertIn("DEPARTED", rows[1])
        self.assertIn("LEAVER", rows[1])

    def test_hidden_vessels_tracked_and_logged_not_shown(self):
        tug = ship(7, "TUG", type_code=52, length=30)
        self.run_at(0, [ship(1)], )
        tracker = Tracker(self.path, 24, 2)
        s = tracker.update([ship(1), tug], self.t0 + timedelta(hours=1), displayed={1})
        self.assertEqual([r["vessel"].mmsi for r in s["in_port"]], [1])   # tug not shown
        self.assertEqual(s["tracked"], 2)                                  # but tracked
        log = os.path.join(self.tmp, "events.csv")
        tracker.log_events(log)
        row = open(log).read().splitlines()[1].split(",")
        self.assertEqual((row[1], row[2], row[5]), ("ARRIVED", "0", "TUG"))

    def test_tags_expire_after_24h(self):
        self.run_at(0, [ship(1)])
        self.run_at(1, [ship(1), ship(2, "NEW")])
        self.run_at(2, [ship(1)])
        s = self.run_at(3, [ship(1)])
        self.assertEqual(len(s["departures"]), 1)
        s = self.run_at(30, [ship(1)])
        self.assertEqual(s["departures"], [])
        self.assertEqual(s["arrivals"], [])


if __name__ == "__main__":
    unittest.main()
