"""Readable names for AIS codes: flags, UN/LOCODE port codes, and destinations.

AIS destinations are free text typed by the crew, so they come in many shapes:
'CA HAL>GB LIV', 'CAHAL', 'HALIFAX NS', 'HFX HBR WORK'. We translate the common
code formats and otherwise show the text as broadcast, in title case.
"""

import re

FLAGS = {
    "AG": "Antigua & Barbuda", "BB": "Barbados", "BE": "Belgium", "BM": "Bermuda",
    "BS": "Bahamas", "CA": "Canada", "CH": "Switzerland", "CN": "China", "CY": "Cyprus",
    "DE": "Germany", "DK": "Denmark", "ES": "Spain", "FI": "Finland", "FO": "Faroe Islands",
    "FR": "France", "GB": "United Kingdom", "GI": "Gibraltar", "GR": "Greece",
    "HK": "Hong Kong", "IE": "Ireland", "IM": "Isle of Man", "IN": "India", "IS": "Iceland",
    "IT": "Italy", "JP": "Japan", "KR": "South Korea", "KY": "Cayman Islands",
    "LR": "Liberia", "LU": "Luxembourg", "MH": "Marshall Islands", "MT": "Malta",
    "NL": "Netherlands", "NO": "Norway", "PA": "Panama", "PH": "Philippines",
    "PL": "Poland", "PT": "Portugal", "SE": "Sweden", "SG": "Singapore", "TR": "Turkey",
    "TW": "Taiwan", "US": "United States", "VC": "St Vincent & Grenadines",
}

# UN/LOCODEs for ports that commonly trade with Halifax. Add more as you spot them.
PORTS = {
    "CAHAL": "Halifax", "CAMTR": "Montreal", "CAQUE": "Quebec City", "CASJB": "Saint John",
    "CASJF": "St. John's", "CASYD": "Sydney NS", "CAPHW": "Point Tupper",
    "USNYC": "New York", "USBOS": "Boston", "USBAL": "Baltimore", "USPHL": "Philadelphia",
    "USORF": "Norfolk", "USCHS": "Charleston", "USSAV": "Savannah", "USJAX": "Jacksonville",
    "USMIA": "Miami", "USHOU": "Houston", "USPEF": "Port Everglades",
    "GBLIV": "Liverpool", "GBSOU": "Southampton", "GBFXT": "Felixstowe",
    "GBLGP": "London Gateway", "IEDUB": "Dublin",
    "DEHAM": "Hamburg", "DEBRV": "Bremerhaven", "NLRTM": "Rotterdam", "BEANR": "Antwerp",
    "FRLEH": "Le Havre", "ESVLC": "Valencia", "ESALG": "Algeciras", "ESBCN": "Barcelona",
    "PTSIE": "Sines", "PTLIS": "Lisbon", "ITGOA": "Genoa", "ITGIT": "Gioia Tauro",
    "MAPTM": "Tanger Med", "MTMAR": "Marsaxlokk", "PLGDN": "Gdansk", "SEGOT": "Gothenburg",
    "ISREY": "Reykjavik", "EGPSD": "Port Said", "LKCMB": "Colombo", "SGSIN": "Singapore",
    "CNSHA": "Shanghai", "CNNGB": "Ningbo", "CNYTN": "Yantian", "HKHKG": "Hong Kong",
    "KRPUS": "Busan", "JPTYO": "Tokyo", "INNSA": "Nhava Sheva", "PAMIT": "Manzanillo PA",
    "JMKIN": "Kingston", "DOCAU": "Caucedo", "BSFPO": "Freeport", "BMHAM": "Hamilton",
}

_LOCODE = re.compile(r"^([A-Z]{2})\s?([A-Z0-9]{3})$")


def flag_name(code):
    return FLAGS.get((code or "").upper(), code or "")


def _port(token):
    token = token.strip().upper()
    m = _LOCODE.match(token)
    if m:
        code = m.group(1) + m.group(2)
        if code in PORTS:
            return PORTS[code]
        return token  # a code we don't know yet: show it as broadcast
    return token.title()


def pretty_destination(dest):
    """'CA HAL>GB LIV' -> ('Halifax', 'Liverpool'); 'CAHAL' -> (None, 'Halifax')."""
    dest = (dest or "").strip()
    if not dest:
        return None, ""
    for sep in (">", "=>", "->"):
        if sep in dest:
            a, b = dest.split(sep, 1)
            return _port(a), _port(b)
    return None, _port(dest)


def destination_text(dest):
    origin, to = pretty_destination(dest)
    if origin and to:
        return f"{origin} → {to}"
    return to
