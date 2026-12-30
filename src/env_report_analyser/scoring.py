"""Transparent weighted severity scoring (0-100).

Every point is explained in `reasons`, so a human can disagree with a rule
instead of trusting a black box. Weights are hand-picked starting points,
not calibrated against labelled incident data.
"""
from __future__ import annotations

from .extraction import SEVERITY_CUES
from .models import ExtractedEntities, SeverityScore

POLLUTANT_POINTS = 9      # per distinct pollutant type, capped
POLLUTANT_CAP = 36
MEDIUM_POINTS = 6         # per affected medium (air/water/soil)
VULNERABLE_POINTS = 8     # per vulnerable group mentioned, capped
VULNERABLE_CAP = 16
BASE = 5                 # any non-empty report starts here


def band_for(score: float) -> str:
    if score >= 70:
        return "critical"
    if score >= 45:
        return "high"
    if score >= 25:
        return "moderate"
    return "low"


def score_severity(entities: ExtractedEntities, text: str = "") -> SeverityScore:
    if not text.strip() and not entities.pollutants:
        return SeverityScore(0.0, "low", ["empty report: no signal"])
    reasons, total = [], float(BASE)
    reasons.append(f"base +{BASE}")

    pts = min(POLLUTANT_CAP, POLLUTANT_POINTS * len(entities.pollutants))
    if pts:
        total += pts
        reasons.append(f"{len(entities.pollutants)} pollutant type(s) +{pts}")

    if entities.media:
        pts = MEDIUM_POINTS * len(entities.media)
        total += pts
        reasons.append(f"media {','.join(entities.media)} +{pts}")

    for cue in entities.severity_cues:
        w = SEVERITY_CUES.get(cue, 0)
        total += w
        reasons.append(f"cue '{cue}' {w:+d}")

    if entities.vulnerable_groups:
        pts = min(VULNERABLE_CAP, VULNERABLE_POINTS * len(entities.vulnerable_groups))
        total += pts
        reasons.append(f"vulnerable {','.join(entities.vulnerable_groups)} +{pts}")

    total = max(0.0, min(100.0, total))
    return SeverityScore(round(total, 1), band_for(total), reasons)
