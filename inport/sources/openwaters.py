"""Open Waters AIS (https://openwaters.io/api/ais/) - free for personal use, no sign-up."""

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from ..models import Vessel, parse_time, clean_text
from .base import SourceError


def _num(value):
    try:
        return None if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return None


def _int(value):
    n = _num(value)
    return None if n is None else int(n)


def feature_to_vessel(feature):
    """Convert one GeoJSON feature from /v1/vessels into a Vessel."""
    p = feature.get("properties", {}) or {}
    coords = (feature.get("geometry") or {}).get("coordinates") or [None, None]
    mmsi = _int(p.get("mmsi") or feature.get("id"))
    if mmsi is None:
        return None
    length = _num(p.get("length"))
    if not length:  # fall back to antenna offsets if length isn't given
        bow, stern = _num(p.get("to_bow")), _num(p.get("to_stern"))
        length = (bow + stern) if bow and stern else None
    beam = _num(p.get("beam"))
    if not beam:
        port, stbd = _num(p.get("to_port")), _num(p.get("to_starboard"))
        beam = (port + stbd) if port and stbd else None
    return Vessel(
        mmsi=mmsi,
        name=clean_text(p.get("name")),
        imo=_int(p.get("imo")) or None,
        callsign=clean_text(p.get("callsign")).replace("?", ""),
        type_code=_int(p.get("type")),
        length=length,
        beam=beam,
        draught=_num(p.get("draught")),
        to_bow=_num(p.get("to_bow")),
        to_stern=_num(p.get("to_stern")),
        to_port=_num(p.get("to_port")),
        to_starboard=_num(p.get("to_starboard")),
        flag=(p.get("flag") or "").strip(),
        destination=clean_text(p.get("destination")),
        eta=(p.get("eta") or "").strip(),
        nav_status=_int(p.get("nav_status")),
        sog=_num(p.get("sog")),
        lon=_num(coords[0]),
        lat=_num(coords[1]),
        seen=parse_time(p.get("seen")),
        source=p.get("source") or "openwaters",
    )


class OpenWatersSource:
    name = "openwaters"

    def __init__(self, bbox, url, max_age="6h", token="", user_agent="InPort", retries=2):
        self.bbox = bbox
        self.url = url
        self.max_age = max_age
        self.token = token
        self.user_agent = user_agent
        self.retries = retries

    def build_url(self):
        params = {"bbox": ",".join(str(x) for x in self.bbox)}
        if self.max_age:
            params["max_age"] = self.max_age
        return f"{self.url}?{urllib.parse.urlencode(params, safe=',')}"

    def fetch(self):
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(self.build_url(), headers=headers)

        last_err = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    payload = json.load(resp)
                break
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                last_err = e
                time.sleep(5 * (attempt + 1))
        else:
            raise SourceError(f"Open Waters request failed: {last_err}")

        vessels = [feature_to_vessel(f) for f in payload.get("features", [])]
        return [v for v in vessels if v is not None]
