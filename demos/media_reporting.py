"""Normalize and aggregate fictional ad metrics with source and coverage."""

import json
from datetime import date
from decimal import Decimal


def summarize(records, start, end):
    start_date, end_date = date.fromisoformat(start), date.fromisoformat(end)
    if start_date > end_date:
        raise ValueError("Start must precede or equal end")

    by_source = {}
    seen = set()
    for row in records:
        day = date.fromisoformat(row["date"])
        if not start_date <= day <= end_date:
            continue
        source = row["source"]
        key = (source, row["campaign"], day)
        if key in seen:
            raise ValueError(f"Duplicate campaign and date: {source}/{row['campaign']}/{day}")
        seen.add(key)
        spend = row["spend_cents"]
        leads = row["leads"]
        if type(spend) is not int or spend < 0:
            raise ValueError("Spend must be a nonnegative integer in cents")
        if leads is not None and (type(leads) is not int or leads < 0):
            raise ValueError("Leads must be a nonnegative integer or null")
        totals = by_source.setdefault(source, {"rows": 0, "spend": 0, "leads": 0, "missing": 0})
        totals["rows"] += 1
        totals["spend"] += spend
        if leads is None:
            totals["missing"] += 1
        else:
            totals["leads"] += leads

    sources = []
    for name, totals in sorted(by_source.items()):
        complete = totals["missing"] == 0
        leads = totals["leads"]
        cpl = Decimal(totals["spend"]) / (100 * leads) if complete and leads else None
        sources.append({
            "source": name,
            "rows": totals["rows"],
            "spend_brl": format(Decimal(totals["spend"]) / 100, ".2f"),
            "known_leads": leads,
            "missing_lead_rows": totals["missing"],
            "cpl_brl": format(cpl, ".2f") if cpl is not None else None,
        })
    return {"start": start, "end": end, "sources": sources}


EXAMPLE = [
    {"source": "Search Demo", "campaign": "spring", "date": "2026-04-01",
     "spend_cents": 9000, "leads": 6},
    {"source": "Search Demo", "campaign": "spring", "date": "2026-04-02",
     "spend_cents": 3000, "leads": 0},
    {"source": "Social Demo", "campaign": "spring", "date": "2026-04-02",
     "spend_cents": 2500, "leads": None},
]


if __name__ == "__main__":
    print(json.dumps(summarize(EXAMPLE, "2026-04-01", "2026-04-02"), indent=2))
