# InPort

An e-ink display of the ships in Halifax Harbour, built on a Raspberry Pi.

InPort checks live AIS data every hour, keeps the large commercial ships (cargo,
tankers, cruise ships), and tracks which ones arrived or departed in the last
24 hours. The e-ink display then cycles through them.

**Status:** the collector and the screen renderer work. You can preview the screens on a PC; the Inky Impression display hasn't been tested yet.

## How it works

```
Open Waters AIS  ─┐
(later: a local   ├─>  filters  ─>  tracker  ─>  data/display.json  ─>  e-ink renderer
 AIS receiver)   ─┘    (big ships)  (arrived /     (cards to cycle)
                                     departed)
```

- **Data source:** [Open Waters AIS](https://openwaters.io/api/ais/) is free for
  personal use and needs no sign-up. Sources are swappable (`inport/sources/`), so a
  local AIS receiver can be added later without touching the rest.
- **Filters:** cargo, tanker and passenger ships of 80 m or more. Tugs, pilots,
  ferries and small craft are dropped. All of this can be changed in `inport/config.py`.
- **Arrivals:** a ship not seen on the previous check is tagged **ARRIVED**.
- **Departures:** a ship missing for two checks in a row is tagged **DEPARTED**.
  Waiting for a second miss avoids false departures from one missed signal.
- **Recent window:** both tags stay on for 24 hours.

## The screens

`show.py` draws 800 × 480 screens for the Inky Impression 7.3" (Spectra 6):

1. An overview of everything in port, plus departures from the last 24 hours.
2. One card per ship. Each card has the name, type, flag, and a top-down outline of
   the hull drawn to a shared scale. It also shows the bridge and GPS antenna
   position the ship broadcasts, the ship's status, destination, ETA, draught,
   call sign and IMO number.

Arrivals get a green badge and departures a red one. The screens use only the
panel's six colours, with anti-aliasing off, so they come out crisp on e-ink.

### Preview on your PC

```bash
pip install pillow
python3 collect.py                  # or: --fixture tests/fixtures/halifax_2026-12-04.json
python3 show.py --preview           # PNGs in data/preview/, all_screens.png shows every screen
python3 show.py --preview --demo    # fakes one arrival and one departure to show the badges
```

In `data/preview/`, each screen is saved twice:
- `*_sim.png`: roughly how the screen will look on the panel.
- `*.png`: the exact pixels sent to the panel.

On Windows, `pip install tzdata` gives exact Halifax time. Without it, InPort falls
back to a built-in AST/ADT rule.

## Data files

InPort doesn't need a database. Everything is saved as plain files in `data/`:

| File | What it holds |
| --- | --- |
| `state.json` | What's in port now, so the next run can tell what changed |
| `display.json` | The cards the e-ink screen cycles through |
| `events.csv` | Every arrival and departure of every vessel, appended forever. It opens in Excel, and you could build monthly stats from it later. |

InPort tracks every vessel heard in the last 6 hours, including tugs, Coast Guard
ships, ferries and so on. Each one gets a `displayed` flag: `1` means it goes on
the screen, `0` means it's tracked and logged but hidden. To see only display
ships in the log, filter `events.csv` on `displayed = 1`.

## Setup on the Raspberry Pi

The collector needs no extra packages. The display needs Pillow and Pimoroni's
`inky` library:

```bash
cd ~
git clone https://github.com/<you>/InPort.git inport
cd inport
python3 -m venv --system-site-packages .venv
.venv/bin/pip install pillow inky
sudo raspi-config nonint do_spi 0 && sudo raspi-config nonint do_i2c 0   # turn on SPI and I2C
python3 collect.py --all      # every tracked vessel, marked shown / hidden
python3 collect.py            # filtered list; starts tracking
.venv/bin/python show.py      # draws the next screen on the display
```

Check Pimoroni's [Getting Started with Inky Impression](https://learn.pimoroni.com/article/getting-started-with-inky-impression)
guide for any install steps that have changed.

The first normal run records a baseline, so nothing is tagged as arrived until
the second run.

### Run it every hour

```bash
crontab -e
```

Add this line:

```
5 * * * * cd /home/pi/inport && /usr/bin/python3 collect.py >> data/collect.log 2>&1
*/5 * * * * cd /home/pi/inport && .venv/bin/python show.py >> data/show.log 2>&1
```

The first line updates the ship data every hour. The second shows the next
screen every 5 minutes. Each e-ink refresh takes about 30 seconds and flashes
while it redraws, so don't rotate much faster than that. If your username isn't
`pi`, change the paths to match.

## Useful commands

| Command | What it does |
| --- | --- |
| `python3 collect.py` | Normal hourly run |
| `python3 collect.py --all` | Shows every vessel, ignoring the filters (useful for tuning them) |
| `python3 collect.py --dry-run` | Shows the result without saving tracker state |
| `python3 collect.py --fixture tests/fixtures/halifax_2026-12-04.json` | Offline test with a real saved snapshot |
| `python3 -m unittest discover tests` | Runs the tests |

## Tuning

These settings are in `inport/config.py`:

- `MIN_LENGTH_M`: raise it to show only the big ships.
- `INCLUDE_CATEGORIES`: remove `"passenger"` to drop cruise ships.
- `ALWAYS_INCLUDE_MMSI`: add favourites by MMSI number, for example a Coast Guard ship.
- `BBOX`: the area covered, given latitude first. The default runs from Sambro and
  the outer anchorage across to Eastern Passage, and up into Bedford Basin.
- `MAX_AGE_HOURS`: ships not heard from in this many hours are treated as gone.

## Files

| Path | Purpose |
| --- | --- |
| `collect.py` | Hourly job: fetch, filter, track, write `data/display.json` |
| `show.py` | Draws the screens; previews on a PC, or shows the next screen on the Pi |
| `inport/render.py` | Screen layouts |
| `inport/names.py` | Flag names and port codes (`CA HAL>GB LIV` → Halifax → Liverpool) |
| `fonts/` | Inter typeface (SIL Open Font License) |
| `inport/config.py` | All settings |
| `inport/sources/` | Data sources (Open Waters now, a local receiver later) |
| `inport/filters.py` | Which vessels to show |
| `inport/tracker.py` | Arrival and departure memory, saved in `data/state.json` |
| `inport/ais_codes.py` | Names for AIS ship-type and status codes |

Data: Open Waters AIS (openwaters.io), which includes AISHub and aisstream.io feeds.
