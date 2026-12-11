"""Human-readable names for AIS ship-type and navigational-status codes (ITU-R M.1371)."""

_HAZARD = {1: "hazardous cat. A", 2: "hazardous cat. B", 3: "hazardous cat. C", 4: "hazardous cat. D"}

_SPECIAL = {
    30: "Fishing", 31: "Towing", 32: "Towing (large)", 33: "Dredging", 34: "Diving ops",
    35: "Military ops", 36: "Sailing", 37: "Pleasure craft",
    50: "Pilot vessel", 51: "Search & rescue", 52: "Tug", 53: "Port tender",
    54: "Anti-pollution", 55: "Law enforcement", 58: "Medical transport", 59: "Non-combatant",
}

_RANGES = [
    (20, 29, "Wing-in-ground"),
    (40, 49, "High-speed craft"),
    (60, 69, "Passenger"),
    (70, 79, "Cargo"),
    (80, 89, "Tanker"),
    (90, 99, "Other"),
]

NAV_STATUS = {
    0: "Under way", 1: "At anchor", 2: "Not under command", 3: "Restricted manoeuvrability",
    4: "Constrained by draught", 5: "Moored", 6: "Aground", 7: "Fishing",
    8: "Under way (sailing)", 15: "Unknown",
}


def ship_type_name(code):
    """Return a readable ship type, e.g. 74 -> 'Cargo (hazardous cat. D)'."""
    if code is None or code == 0:
        return "Unknown type"
    if code in _SPECIAL:
        return _SPECIAL[code]
    for lo, hi, name in _RANGES:
        if lo <= code <= hi:
            hazard = _HAZARD.get(code % 10) if name in ("Cargo", "Tanker", "Passenger") else None
            return f"{name} ({hazard})" if hazard else name
    return f"Type {code}"


def ship_category(code):
    """Broad category used for filtering: 'cargo', 'tanker', 'passenger', or 'other'."""
    if code is None:
        return "unknown"
    if 60 <= code <= 69:
        return "passenger"
    if 70 <= code <= 79:
        return "cargo"
    if 80 <= code <= 89:
        return "tanker"
    if code == 0:
        return "unknown"
    return "other"


def nav_status_name(code):
    if code is None:
        return "Unknown"
    return NAV_STATUS.get(code, "Unknown")
