"""Rule-based structured extraction.

Honest limitation: this is keyword/regex matching, not NER. It will miss
paraphrases and can false-positive on negations ("no oil spill was found").
The point is a transparent, offline baseline an LLM provider can improve on.
"""
from __future__ import annotations

import re

from .models import ExtractedEntities

POLLUTANTS = {
    "oil spill": ["oil spill", "oil slick", "crude oil"],
    "smoke": ["smoke", "smog", "soot"],
    "particulate matter": ["pm2.5", "pm10", "particulate", "dust cloud"],
    "sewage": ["sewage", "untreated wastewater", "effluent"],
    "chemical leak": ["chemical leak", "ammonia leak", "gas leak", "chlorine"],
    "plastic waste": ["plastic waste", "plastic bottles", "microplastic"],
    "heavy metals": ["lead", "mercury", "cadmium", "chromium", "arsenic"],
    "pesticide": ["pesticide", "insecticide", "herbicide"],
    "industrial discharge": ["industrial discharge", "factory discharge", "chemical discharge"],
    "garbage burning": ["garbage burning", "waste burning", "burning trash", "landfill fire"],
    "noise": ["noise pollution", "loud blasting"],
    "algal bloom": ["algal bloom", "eutrophication"],
}

MEDIA_KEYWORDS = {
    "air": ["air", "smoke", "smog", "dust", "fumes", "breathing", "aqi", "atmosphere"],
    "water": ["river", "lake", "pond", "water", "stream", "groundwater", "drain", "canal", "fish"],
    "soil": ["soil", "land", "field", "ground", "farmland", "contaminated earth"],
}

SEVERITY_CUES = {
    "evacuation": 18, "hospitalised": 16, "hospitalized": 16, "deaths": 20,
    "died": 20, "dead fish": 14, "fish kill": 14, "emergency": 14,
    "severe": 10, "critical": 12, "hazardous": 12, "toxic": 10,
    "widespread": 8, "spreading": 8, "unbreathable": 12, "choking": 10,
    "foul smell": 5, "discolouration": 5, "discoloration": 5,
    "minor": -6, "small": -3, "contained": -8, "under control": -10,
}

VULNERABLE = ["school", "hospital", "children", "elderly", "kindergarten", "orphanage"]

_DATE_PATTERNS = [
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b", re.I),
    re.compile(r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b", re.I),
]

# "in Rohini", "near Yamuna Bank", "at Sector 62" -- capitalised phrase after a preposition
_LOCATION_RE = re.compile(
    r"\b(?:in|at|near|around|from)\s+([A-Z][A-Za-z]+(?:\s+(?:[A-Z][A-Za-z]+|\d+)){0,3})"
)
_LOCATION_STOP = {"The", "A", "An", "This", "It", "On", "December", "January"}


def _find_keywords(lowered: str, mapping: dict) -> list:
    found = []
    for canonical, variants in mapping.items():
        if any(v in lowered for v in variants):
            found.append(canonical)
    return found


def extract(text: str) -> ExtractedEntities:
    if not text or not text.strip():
        return ExtractedEntities()
    lowered = text.lower()

    locations, seen = [], set()
    for match in _LOCATION_RE.finditer(text):
        loc = match.group(1).strip(" .,")
        if loc.split()[0] in _LOCATION_STOP or loc.lower() in seen:
            continue
        seen.add(loc.lower())
        locations.append(loc)

    dates, dseen = [], set()
    for pat in _DATE_PATTERNS:
        for m in pat.finditer(text):
            if m.group(0) not in dseen:
                dseen.add(m.group(0))
                dates.append(m.group(0))

    media = [m for m, kws in MEDIA_KEYWORDS.items()
             if any(re.search(rf"\b{re.escape(k)}\b", lowered) for k in kws)]

    return ExtractedEntities(
        locations=locations,
        pollutants=_find_keywords(lowered, POLLUTANTS),
        severity_cues=[c for c in SEVERITY_CUES if c in lowered],
        dates=dates,
        media=media,
        vulnerable_groups=[v for v in VULNERABLE if re.search(rf"\b{v}\b", lowered)],
    )
