"""Trace fictional confirmed sales to explicit lead and click identifiers."""

import argparse
import json
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from typing import TypeVar


@dataclass(frozen=True)
class Click:
    advertiser: str
    id: str
    occurred_at: datetime
    source: str


@dataclass(frozen=True)
class Lead:
    advertiser: str
    id: str
    occurred_at: datetime
    source: str
    click_id: str | None


@dataclass(frozen=True)
class Sale:
    advertiser: str
    id: str
    occurred_at: datetime
    source: str
    lead_id: str | None
    confirmed: bool


Record = TypeVar("Record", Click, Lead, Sale)


def index_records(records: Iterable[Record]) -> dict[tuple[str, str], Record | None]:
    by_key: dict[tuple[str, str], Record | None] = {}
    for record in records:
        if record.occurred_at.utcoffset() is None:
            raise ValueError("Event timestamps must include a time zone")
        record = replace(record, occurred_at=record.occurred_at.astimezone(timezone.utc))
        key = (record.advertiser, record.id)
        if key not in by_key:
            by_key[key] = record
        elif by_key[key] != record:
            by_key[key] = None
    return by_key


def trace_event(kind: str, event: Click | Lead | Sale) -> dict[str, str]:
    return {
        "kind": kind,
        "id": event.id,
        "source": event.source,
        "occurred_at": event.occurred_at.isoformat(),
    }


def resolve_sale(
    sale: Sale,
    leads: dict[tuple[str, str], Lead | None],
    clicks: dict[tuple[str, str], Click | None],
    window: timedelta,
) -> tuple[str, list[dict[str, str]]]:
    trace = [trace_event("sale", sale)]
    if not sale.confirmed:
        return "sale_not_confirmed", trace

    if sale.lead_id is None:
        return "missing_lead", trace
    lead_key = (sale.advertiser, sale.lead_id)
    if lead_key not in leads:
        return "missing_lead", trace
    lead = leads[lead_key]
    if lead is None:
        return "ambiguous_lead", trace
    trace.insert(0, trace_event("lead", lead))

    if lead.click_id is None:
        return "missing_click", trace
    click_key = (lead.advertiser, lead.click_id)
    if click_key not in clicks:
        return "missing_click", trace
    click = clicks[click_key]
    if click is None:
        return "ambiguous_click", trace
    trace.insert(0, trace_event("click", click))

    clicked_at = click.occurred_at
    captured_at = lead.occurred_at
    sold_at = sale.occurred_at
    if not clicked_at <= captured_at <= sold_at:
        return "invalid_event_order", trace
    if sold_at - clicked_at > window:
        return "outside_window", trace
    return "attributed", trace


def attribute_sales(
    clicks: Iterable[Click], leads: Iterable[Lead], sales: Iterable[Sale], *, window_days: int = 7,
) -> dict:
    """Match confirmed sales using tenant-scoped IDs and an inclusive click-to-sale window."""
    if type(window_days) is not int or not 1 <= window_days <= timedelta.max.days:
        raise ValueError("The attribution window must be a positive integer within timedelta range")
    window = timedelta(days=window_days)
    click_index = index_records(clicks)
    lead_index = index_records(leads)
    sale_index = index_records(sales)
    results = []
    for (advertiser, sale_id), sale in sorted(sale_index.items()):
        status, trace = ("ambiguous_sale", []) if sale is None else resolve_sale(
            sale, lead_index, click_index, window,
        )
        results.append({"advertiser": advertiser, "sale_id": sale_id, "status": status, "trace": trace})
    return {"click_to_sale_window_days": window_days, "sales": results}


def demo(window_days: int) -> dict:
    first = datetime(2026, 4, 1, 15, tzinfo=timezone.utc)
    second = first + timedelta(days=1)
    third = second + timedelta(days=1)
    clicks = [
        Click("studio-demo", "click-01", first, "search-fixture"),
        Click("studio-demo", "click-02", first, "search-fixture"),
        Click("studio-demo", "click-02", first, "social-fixture"),
    ]
    leads = [
        Lead("studio-demo", "lead-01", second, "form-fixture", "click-01"),
        Lead("studio-demo", "lead-02", second, "form-fixture", "click-02"),
        Lead("shop-demo", "lead-01", second, "form-fixture", "click-01"),
    ]
    sales = [
        Sale("studio-demo", "sale-01", third, "crm-fixture", "lead-01", True),
        Sale("studio-demo", "sale-02", third, "crm-fixture", "lead-02", True),
        Sale("studio-demo", "sale-03", third, "crm-fixture", "lead-01", False),
        Sale("shop-demo", "sale-01", third, "crm-fixture", "lead-01", True),
    ]
    return attribute_sales(clicks, leads, sales, window_days=window_days)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window-days", type=int, default=7, help="Inclusive click-to-sale window")
    args = parser.parse_args()
    try:
        result = demo(args.window_days)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
