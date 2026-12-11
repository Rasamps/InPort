"""Halifax local time (AST/ADT), with a fallback for Windows.

Windows Python has no built-in time-zone database, so zoneinfo fails there unless
the 'tzdata' package is installed. The fallback applies the Canadian DST rule
(2nd Sunday in March to 1st Sunday in November, 2 a.m. local).
"""

from datetime import datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    _HALIFAX = ZoneInfo("America/Halifax")
except Exception:  # ZoneInfoNotFoundError on Windows without tzdata
    _HALIFAX = None


def _nth_sunday(year, month, n):
    d = datetime(year, month, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)  # first Sunday
    return d + timedelta(weeks=n - 1)


def to_halifax(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    if _HALIFAX is not None:
        return dt.astimezone(_HALIFAX)
    utc = dt.astimezone(timezone.utc).replace(tzinfo=None)
    start = _nth_sunday(utc.year, 3, 2) + timedelta(hours=6)   # 2 a.m. AST = 06:00 UTC
    end = _nth_sunday(utc.year, 11, 1) + timedelta(hours=5)    # 2 a.m. ADT = 05:00 UTC
    dst = start <= utc < end
    offset = timedelta(hours=-3 if dst else -4)
    return dt.astimezone(timezone(offset, "ADT" if dst else "AST"))


def fmt_time(dt):
    """'23:16 AST'"""
    local = to_halifax(dt)
    return f"{local:%H:%M} {local.tzname()}" if local else ""


def fmt_day_time(dt, now=None):
    """'today 14:20', 'yesterday 22:05' or 'Wed 14:20' (Halifax time)."""
    local = to_halifax(dt)
    if local is None:
        return ""
    today = to_halifax(now or datetime.now(timezone.utc)).date()
    if local.date() == today:
        day = "today"
    elif local.date() == today - timedelta(days=1):
        day = "yesterday"
    else:
        day = f"{local:%a}"
    return f"{day} {local:%H:%M}"
