"""Address text normalization: U.S. state names and common city nicknames. Pure text, no datasets.

Shared because both the Offer Parser (office city) and the Lifestyle Agent (the user's home city) read
"City, ST" strings typed by people. It knows nothing about metros, rents, wages or taxes.
"""

from __future__ import annotations

import re
from typing import Optional

US_STATES = {
    "alabama": "AL",
    "alaska": "AK",
    "arizona": "AZ",
    "arkansas": "AR",
    "california": "CA",
    "colorado": "CO",
    "connecticut": "CT",
    "delaware": "DE",
    "district of columbia": "DC",
    "florida": "FL",
    "georgia": "GA",
    "hawaii": "HI",
    "idaho": "ID",
    "illinois": "IL",
    "indiana": "IN",
    "iowa": "IA",
    "kansas": "KS",
    "kentucky": "KY",
    "louisiana": "LA",
    "maine": "ME",
    "maryland": "MD",
    "massachusetts": "MA",
    "michigan": "MI",
    "minnesota": "MN",
    "mississippi": "MS",
    "missouri": "MO",
    "montana": "MT",
    "nebraska": "NE",
    "nevada": "NV",
    "new hampshire": "NH",
    "new jersey": "NJ",
    "new mexico": "NM",
    "new york": "NY",
    "north carolina": "NC",
    "north dakota": "ND",
    "ohio": "OH",
    "oklahoma": "OK",
    "oregon": "OR",
    "pennsylvania": "PA",
    "rhode island": "RI",
    "south carolina": "SC",
    "south dakota": "SD",
    "tennessee": "TN",
    "texas": "TX",
    "utah": "UT",
    "vermont": "VT",
    "virginia": "VA",
    "washington": "WA",
    "west virginia": "WV",
    "wisconsin": "WI",
    "wyoming": "WY",
}
STATE_CODES = set(US_STATES.values())

CITY_ALIASES = {
    "nyc": ("New York", "NY"),
    "new york city": ("New York", "NY"),
    "manhattan": ("New York", "NY"),
    "brooklyn": ("New York", "NY"),
    "queens": ("New York", "NY"),
    "bronx": ("New York", "NY"),
    "the bronx": ("New York", "NY"),
    "staten island": ("New York", "NY"),
    "long island city": ("New York", "NY"),
    "sf": ("San Francisco", "CA"),
    "philly": ("Philadelphia", "PA"),
    "la": ("Los Angeles", "CA"),
    "dc": ("Washington", "DC"),
    "washington dc": ("Washington", "DC"),
    "washington d.c.": ("Washington", "DC"),
    "st louis": ("St. Louis", "MO"),
    "saint louis": ("St. Louis", "MO"),
    "vegas": ("Las Vegas", "NV"),
    "slc": ("Salt Lake City", "UT"),
    "nashville-davidson": ("Nashville", "TN"),
}


def normalize_state(s: Optional[str]) -> Optional[str]:
    """'Arizona' / 'az' / 'Ariz.' -> 'AZ'."""
    if not s:
        return None
    t = s.strip().rstrip(".").lower()
    if t.upper() in STATE_CODES:
        return t.upper()
    if t in US_STATES:
        return US_STATES[t]
    for name, code in US_STATES.items():
        if name.startswith(t) and len(t) >= 4:
            return code
    return None


def split_city_state(text: str) -> tuple[Optional[str], Optional[str]]:
    """'Tucson, AZ' -> ('Tucson', 'AZ'); 'Austin Texas' -> ('Austin', 'TX')."""
    if not text:
        return None, None
    t = re.sub(r"\s+", " ", text.strip())
    m = re.match(r"^(.*?)[,\s]+([A-Za-z .]{2,20})$", t)
    if m:
        st = normalize_state(m.group(2))
        if st:
            return m.group(1).strip(" ,"), st
    alias = CITY_ALIASES.get(t.lower())
    if alias:
        return alias
    return t, None
