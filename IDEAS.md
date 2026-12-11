# InPort — ideas for later

Parked ideas. None of these are needed for the first version.

## Rotation on busy days
How long a full loop takes: (1 overview + ships in port + departures from the last 24 h) × 5 min.
Once there's real data from a few weeks at Dad's, pick one of these if loops get too long:

- **Cap the cards.** Show cards for the N largest ships plus anything that arrived
  or departed today. Everything still appears in the overview list.
- **Repeat the overview.** Show it every 3rd or 4th screen instead of once per loop.
- **Fold departures into the overview.** No separate card for departed ships.
- **Stable rotation order.** Hourly data updates can reshuffle the list mid-loop,
  which occasionally skips or repeats a card. Rotating by MMSI instead of list
  position would fix that.

## Overview screen extras
With only 2–3 ships in port, the overview has spare room.

- A simple harbour map with a dot for each ship (Bedford Basin, the Narrows, the
  inner harbour, the outer anchorage).
- An "Expected next" list from ETAs, or from the Port of Halifax Vessel Forecast Summary.
- Ships waiting at the outer anchorage shown as their own "waiting to come in" group.

## More ship details
- Speed and heading for ships under way.
- Time in port: "In port 3 days".
- Year built, gross tonnage and owner. AIS doesn't include these, so they'd need
  another data source.

## Which ships to show
- Opt-in for Coast Guard ships (Sir William Alexander, Earl Grey, etc.) via
  `ALWAYS_INCLUDE_MMSI`. Their arrivals and departures are already logged with
  displayed = 0.

## Hardware
- **Local AIS receiver at Dad's** (dAISy or RTL-SDR + AIS-catcher, plus a marine VHF
  antenna). Worth adding if the free feed gets unreliable or misses ships. It would
  also feed AISHub and Open Waters, which earns contributor API access.
- **Use the Inky Impression's four buttons:** next or previous screen, jump to the
  overview, refresh now.
- **Frame:** a deep shadow-box 13 × 18 cm frame, or a 3D-printed back that holds the Pi 4.

## Design tweaks
- (Add notes here after seeing it on the real panel.)
