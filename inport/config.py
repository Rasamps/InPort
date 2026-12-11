"""InPort settings. Edit these to tune what shows up on the display."""

# --- Area -------------------------------------------------------------------
# Halifax Harbour plus its approaches: from Sambro / Chebucto Head and the outer
# anchorage, across to Eastern Passage and Hartlen Point, up through the Narrows
# into Bedford Basin (Fairview Cove container terminal and the Basin anchorage).
# Order is (min_lat, min_lon, max_lat, max_lon) - latitude first, as Open Waters expects.
BBOX = (44.44, -63.70, 44.74, -63.42)

# --- Data source --------------------------------------------------------------
SOURCE = "openwaters"              # later: "receiver" for a local AIS receiver
OPENWATERS_URL = "https://ais.openwaters.io/v1/vessels"
OPENWATERS_TOKEN = ""              # optional free personal token for higher limits
# Ignore ships not heard from in this long. Open Waters defaults to 7 days, which
# leaves "ghost" ships that already sailed or switched their transponder off.
MAX_AGE_HOURS = 6
USER_AGENT = "InPort/0.1 (Raspberry Pi harbour display; personal use)"

# --- Which vessels to show ----------------------------------------------------
# Broad AIS categories to keep: "cargo", "tanker", "passenger", "other", "unknown"
INCLUDE_CATEGORIES = {"cargo", "tanker", "passenger"}
MIN_LENGTH_M = 80                  # drops tugs, pilots, ferries, fishing boats
# Ships with no type set but at least this long are kept anyway (big ships sometimes
# broadcast type 0).
UNKNOWN_TYPE_MIN_LENGTH_M = 120
ALWAYS_INCLUDE_MMSI = set()        # favourites that bypass the filters
ALWAYS_EXCLUDE_MMSI = set()        # anything you never want to see

# --- Arrivals and departures --------------------------------------------------
RECENT_HOURS = 24                  # how long the ARRIVED / DEPARTED tag stays on
DEPARTURE_MISSES = 2               # runs a ship must be missing before it counts as gone

# --- Files --------------------------------------------------------------------
STATE_FILE = "data/state.json"     # tracker memory between runs
EVENTS_FILE = "data/events.csv"    # permanent log of every arrival and departure
DISPLAY_FILE = "data/display.json" # what the e-ink renderer reads
