"""The Vessel record every data source produces."""

from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from typing import Optional

from .ais_codes import ship_type_name, ship_category, nav_status_name


def clean_text(value):
    """Tidy AIS free text: 'HALIFAX-------' -> 'HALIFAX', 'CAHAL _' -> 'CAHAL'."""
    text = " ".join(str(value or "").split())
    return text.strip(" -_@,").strip()


def parse_time(value):
    """Parse an ISO-8601 timestamp like '2026-12-04T03:15:44Z' into an aware datetime."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class Vessel:
    mmsi: int
    name: str = ""
    imo: Optional[int] = None
    callsign: str = ""
    type_code: Optional[int] = None
    length: Optional[float] = None   # metres
    beam: Optional[float] = None     # metres
    draught: Optional[float] = None  # metres
    to_bow: Optional[float] = None   # GPS antenna position, metres from each end/side
    to_stern: Optional[float] = None
    to_port: Optional[float] = None
    to_starboard: Optional[float] = None
    flag: str = ""                   # ISO country code, e.g. 'CA'
    destination: str = ""
    eta: str = ""                    # as broadcast, 'MM-DD HH:MM' UTC
    nav_status: Optional[int] = None
    sog: Optional[float] = None      # speed over ground, knots
    lat: Optional[float] = None
    lon: Optional[float] = None
    seen: Optional[datetime] = None  # last time any message was heard
    source: str = ""

    @property
    def type_name(self):
        return ship_type_name(self.type_code)

    @property
    def category(self):
        return ship_category(self.type_code)

    @property
    def status_name(self):
        # Many ships leave nav status at 'under way' while tied up; trust speed too.
        if self.nav_status in (1, 5):
            return nav_status_name(self.nav_status)
        if self.sog is not None and self.sog < 0.5:
            return "Stationary"
        return nav_status_name(self.nav_status)

    @property
    def is_stationary(self):
        return self.nav_status in (1, 5) or (self.sog is not None and self.sog < 0.5)

    @property
    def display_name(self):
        return self.name.strip() or f"MMSI {self.mmsi}"

    def to_dict(self):
        d = asdict(self)
        d["seen"] = self.seen.isoformat() if self.seen else None
        return d

    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        d["seen"] = parse_time(d.get("seen"))
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in d.items() if k in known})
