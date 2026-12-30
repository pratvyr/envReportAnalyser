"""JSON / CSV / plain-text export of analysis results."""
from __future__ import annotations

import csv
import io
import json


def to_json(results: list) -> str:
    return json.dumps([r.to_dict() for r in results], indent=2, ensure_ascii=False)


def to_csv(results: list) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["report_id", "cluster_id", "severity_score", "severity_band",
                     "media", "pollutants", "locations", "dates",
                     "vulnerable_groups", "provider", "summary"])
    for r in results:
        e = r.entities
        writer.writerow([r.report_id, r.cluster_id, r.severity.score, r.severity.band,
                         ";".join(e.media), ";".join(e.pollutants),
                         ";".join(e.locations), ";".join(e.dates),
                         ";".join(e.vulnerable_groups), r.provider, r.summary])
    return buf.getvalue()


def to_text(results: list) -> str:
    lines = []
    for r in results:
        e = r.entities
        lines.append(f"[{r.report_id}] cluster={r.cluster_id} "
                     f"severity={r.severity.score}/100 ({r.severity.band}) "
                     f"provider={r.provider}")
        lines.append(f"  media={e.media or '-'} pollutants={e.pollutants or '-'}")
        lines.append(f"  locations={e.locations or '-'} dates={e.dates or '-'}")
        lines.append(f"  why: {'; '.join(r.severity.reasons)}")
        lines.append(f"  summary: {r.summary}")
    return "\n".join(lines)
