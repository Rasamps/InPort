"""Two separate questions:

- is_fresh: has this ship been heard recently enough to count as here at all?
  Stale ships are treated as gone and aren't tracked.
- is_displayed: of the ships that are here, which go on the e-ink display?
  Everything fresh is still tracked and logged, with displayed = 1 or 0.
"""

from datetime import timedelta


def is_fresh(vessel, cfg, ref_time=None):
    if ref_time is None or vessel.seen is None:
        return True
    return ref_time - vessel.seen <= timedelta(hours=cfg.MAX_AGE_HOURS)


def is_displayed(vessel, cfg):
    if vessel.mmsi in cfg.ALWAYS_EXCLUDE_MMSI:
        return False
    if vessel.mmsi in cfg.ALWAYS_INCLUDE_MMSI:
        return True

    if vessel.category == "unknown":
        return bool(vessel.length and vessel.length >= cfg.UNKNOWN_TYPE_MIN_LENGTH_M)

    if vessel.category not in cfg.INCLUDE_CATEGORIES:
        return False

    if vessel.length is None:
        # Big commercial ships nearly always broadcast their size. Allow a missing
        # length only for cargo and tankers; small passenger boats often omit it.
        return vessel.category in ("cargo", "tanker")
    return vessel.length >= cfg.MIN_LENGTH_M


def keep(vessel, cfg, ref_time=None):
    return is_fresh(vessel, cfg, ref_time) and is_displayed(vessel, cfg)


def filter_vessels(vessels, cfg, ref_time=None):
    return [v for v in vessels if keep(v, cfg, ref_time)]
